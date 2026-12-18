"""Background webcam capture & tracking loop emitting Qt signals."""

from __future__ import annotations

import sys
import threading
import time
from typing import Optional

import cv2
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from src.config import AppConfig
from src.control.click_detector import ClickDetector, EyeState
from src.control.cursor import CursorController
from src.vision.tracker import GazeTracker


def list_camera_devices(max_indices: int = 4) -> list[tuple[int, str]]:
    """Return available (index, human_name) pairs for camera selection."""
    if sys.platform == "darwin":
        try:
            import AVFoundation  # type: ignore

            types = [AVFoundation.AVCaptureDeviceTypeBuiltInWideAngleCamera]
            if hasattr(AVFoundation, "AVCaptureDeviceTypeContinuityCamera"):
                types.append(AVFoundation.AVCaptureDeviceTypeContinuityCamera)
            if hasattr(AVFoundation, "AVCaptureDeviceTypeExternal"):
                types.append(AVFoundation.AVCaptureDeviceTypeExternal)
            session = (
                AVFoundation.AVCaptureDeviceDiscoverySession
                .discoverySessionWithDeviceTypes_mediaType_position_(
                    types,
                    AVFoundation.AVMediaTypeVideo,
                    AVFoundation.AVCaptureDevicePositionUnspecified,
                )
            )
            devices = list(session.devices())
            if devices:
                return [(i, str(d.localizedName())) for i, d in enumerate(devices)]
        except Exception:
            pass

    return [(i, f"Camera {i}" + (" (Default)" if i == 0 else "")) for i in range(max_indices)]


class TrackingWorker(QThread):
    """Runs webcam capture, FaceLandmarker, cursor movement, and click detection."""

    frame_processed = pyqtSignal(object)  # np.ndarray (RGB) or None
    status_updated = pyqtSignal(bool, str, float, float)  # face_detected, eye_state, left_blink, right_blink
    click_triggered = pyqtSignal(str)  # "left" or "right"
    direction_updated = pyqtSignal(float, float)  # step_x, step_y cursor delta
    error_occurred = pyqtSignal(str)

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self._lock = threading.Lock()
        self._config = config
        self._running = False
        self._tracking_active = False  # True = move OS cursor & click; False = paused (still updates preview/test)
        self._emit_preview = False
        self._recenter_requested = False
        self._camera_restart_requested = False

        self._cursor = CursorController()
        self._click_detector = ClickDetector()
        self._last_gaze: tuple[float, float] = (0.5, 0.5)
        self._blink_hold_until_ms: int = 0
        self._was_blink_frozen: bool = False

    def update_config(self, config: AppConfig) -> None:
        with self._lock:
            camera_changed = config.camera_index != self._config.camera_index
            mode_changed = config.click_mode != self._config.click_mode
            self._config = config
            if mode_changed:
                self._click_detector.reset()
            if camera_changed:
                self._camera_restart_requested = True

    def set_tracking_active(self, active: bool) -> None:
        with self._lock:
            if active != self._tracking_active:
                self._tracking_active = active
                self._cursor.reset()
                self._click_detector.reset()

    def is_tracking_active(self) -> bool:
        with self._lock:
            return self._tracking_active

    def set_emit_preview(self, enabled: bool) -> None:
        with self._lock:
            self._emit_preview = enabled

    def request_recenter(self) -> None:
        with self._lock:
            self._recenter_requested = True

    def stop(self) -> None:
        self._running = False
        self.wait(3000)

    def _open_camera(self, index: int) -> Optional[cv2.VideoCapture]:
        if sys.platform == "darwin":
            cap = cv2.VideoCapture(index, cv2.CAP_AVFOUNDATION)
        else:
            cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            cap.release()
            return None
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        return cap

    def run(self) -> None:
        self._running = True
        try:
            tracker = GazeTracker()
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return

        with self._lock:
            cam_idx = self._config.camera_index
        cap = self._open_camera(cam_idx)
        if cap is None:
            self.error_occurred.emit(
                f"Could not open camera index {cam_idx}. "
                "Check Camera permissions or try another camera index in Settings."
            )
            tracker.close()
            return

        failed_reads = 0
        try:
            while self._running:
                with self._lock:
                    cfg = self._config
                    active = self._tracking_active
                    want_preview = self._emit_preview
                    restart_cam = self._camera_restart_requested
                    self._camera_restart_requested = False

                if restart_cam:
                    cap.release()
                    failed_reads = 0
                    cap = self._open_camera(cfg.camera_index)
                    if cap is None:
                        self.error_occurred.emit(
                            f"Could not open camera index {cfg.camera_index}."
                        )
                        break

                ok, bgr_frame = cap.read()
                if not ok or bgr_frame is None:
                    failed_reads += 1
                    if failed_reads >= 90:  # ~2-3 seconds with no frames
                        self.error_occurred.emit(
                            f"Camera index {cfg.camera_index} is not streaming frames. "
                            "Check Camera permissions or switch Camera Index in Settings "
                            "(e.g. if iPhone Continuity Camera is on index 0)."
                        )
                        break
                    time.sleep(0.03)
                    continue
                failed_reads = 0

                if cfg.mirror_camera:
                    bgr_frame = cv2.flip(bgr_frame, 1)

                rgb_frame = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
                ts_ms = int(time.monotonic() * 1000)

                result = tracker.process_frame(
                    rgb_frame,
                    ts_ms,
                    draw_debug=want_preview and cfg.show_debug_overlay,
                )

                # When frame is horizontally mirrored, MediaPipe swaps anatomical L/R;
                # restore real-world left/right eye semantics so left eye -> left click.
                if cfg.mirror_camera:
                    left_blink = result.right_blink
                    right_blink = result.left_blink
                else:
                    left_blink = result.left_blink
                    right_blink = result.right_blink

                if result.face_detected:
                    self._last_gaze = (result.gaze_x, result.gaze_y)
                    with self._lock:
                        if self._recenter_requested:
                            self._cursor.recenter(result.gaze_x, result.gaze_y)
                            self._recenter_requested = False

                    click_res = self._click_detector.update(
                        left_blink,
                        right_blink,
                        ts_ms,
                        cfg,
                    )
                    eye_state: EyeState = click_res.eye_state

                    if active:
                        freeze_thresh = min(0.28, cfg.blink_threshold * 0.55)
                        eye_closing = max(left_blink, right_blink) >= freeze_thresh
                        if eye_closing:
                            self._blink_hold_until_ms = ts_ms + 160
                            self._was_blink_frozen = True
                            self.direction_updated.emit(0.0, 0.0)
                        elif ts_ms < self._blink_hold_until_ms:
                            self._was_blink_frozen = True
                            self.direction_updated.emit(0.0, 0.0)
                        else:
                            if self._was_blink_frozen:
                                self._cursor.sync_anchor(result.gaze_x, result.gaze_y, cfg)
                                self._was_blink_frozen = False
                            try:
                                self._cursor.move_cursor(result.gaze_x, result.gaze_y, cfg)
                                sx, sy = self._cursor.last_step
                                self.direction_updated.emit(float(sx), float(sy))
                            except Exception:
                                # e.g. PyAutoGUI FailSafeException if user slams cursor to corner
                                self.set_tracking_active(False)
                                self.error_occurred.emit(
                                    "Tracking paused by PyAutoGUI Failsafe (cursor moved to screen corner)."
                                )

                        if click_res.action is not None:
                            try:
                                self._cursor.perform_click(click_res.action)
                            except Exception:
                                pass
                    else:
                        self._was_blink_frozen = False
                        self.direction_updated.emit(0.0, 0.0)

                    if click_res.action is not None:
                        self.click_triggered.emit(click_res.action)

                    self.status_updated.emit(
                        True,
                        eye_state,
                        left_blink,
                        right_blink,
                    )
                else:
                    self.status_updated.emit(False, "open", 0.0, 0.0)

                if want_preview:
                    preview_img: np.ndarray = (
                        result.debug_frame_rgb
                        if result.debug_frame_rgb is not None
                        else rgb_frame
                    )
                    self.frame_processed.emit(preview_img)

                # Cap loop gently to ~30fps
                time.sleep(0.005)
        finally:
            cap.release()
            tracker.close()
