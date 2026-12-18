"""MediaPipe FaceLandmarker wrapper for iris gaze estimation and blink blendshapes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import FaceLandmarker, FaceLandmarkerOptions, RunningMode

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "assets" / "face_landmarker.task"

# MediaPipe 478-landmark indices
_RIGHT_EYE_OUTER = 33
_RIGHT_EYE_INNER = 133
_RIGHT_EYE_TOP = 159
_RIGHT_EYE_BOTTOM = 145
_RIGHT_IRIS_CENTER = 468

_LEFT_EYE_INNER = 362
_LEFT_EYE_OUTER = 263
_LEFT_EYE_TOP = 386
_LEFT_EYE_BOTTOM = 374
_LEFT_IRIS_CENTER = 473

# Eye-corner stability: vertical iris travel is narrower than horizontal, so apply separate gains
_X_IRIS_GAIN = 2.5
_Y_IRIS_GAIN = 4.2
_X_HEAD_GAIN = 0.85
_Y_HEAD_GAIN = 1.15
_SINGLE_EYE_OPEN_CUTOFF = 0.25


@dataclass
class TrackingFrame:
    """Per-frame output from FaceLandmarker."""

    face_detected: bool
    gaze_x: float = 0.5
    gaze_y: float = 0.5
    left_blink: float = 0.0
    right_blink: float = 0.0
    debug_frame_rgb: Optional[np.ndarray] = None


class GazeTracker:
    """Extracts normalized iris gaze and eyeBlinkLeft/Right blendshapes."""

    def __init__(self, model_path: Path = DEFAULT_MODEL_PATH) -> None:
        if not model_path.exists():
            raise FileNotFoundError(
                f"FaceLandmarker model not found at {model_path}. "
                "Please ensure assets/face_landmarker.task is present."
            )
        options = FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            running_mode=RunningMode.VIDEO,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
            output_face_blendshapes=True,
            output_facial_transformation_matrixes=False,
        )
        self._landmarker = FaceLandmarker.create_from_options(options)
        self._last_ts_ms: int = -1

    def close(self) -> None:
        """Release MediaPipe resources."""
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None  # type: ignore[assignment]

    def process_frame(
        self,
        rgb_frame: np.ndarray,
        timestamp_ms: int,
        draw_debug: bool = False,
    ) -> TrackingFrame:
        """Run FaceLandmarker on an RGB frame and return gaze + blink scores."""
        # MediaPipe VIDEO mode requires strictly increasing timestamps
        if timestamp_ms <= self._last_ts_ms:
            timestamp_ms = self._last_ts_ms + 1
        self._last_ts_ms = timestamp_ms

        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)

        if not result.face_landmarks or not result.face_blendshapes:
            return TrackingFrame(
                face_detected=False,
                debug_frame_rgb=rgb_frame.copy() if draw_debug else None,
            )

        landmarks = result.face_landmarks[0]
        blendshapes = {b.category_name: b.score for b in result.face_blendshapes[0]}
        left_blink = float(blendshapes.get("eyeBlinkLeft", 0.0))
        right_blink = float(blendshapes.get("eyeBlinkRight", 0.0))

        gaze_x, gaze_y = self._compute_gaze(landmarks, left_blink, right_blink)

        debug_img = None
        if draw_debug:
            debug_img = self._draw_debug_overlay(rgb_frame.copy(), landmarks)

        return TrackingFrame(
            face_detected=True,
            gaze_x=gaze_x,
            gaze_y=gaze_y,
            left_blink=left_blink,
            right_blink=right_blink,
            debug_frame_rgb=debug_img,
        )

    @staticmethod
    def _eye_corner_offset(
        landmarks: list,
        iris_idx: int,
        corner_a_idx: int,
        corner_b_idx: int,
    ) -> tuple[float, float, float, float]:
        """Compute iris offset normalized by rigid eye corners (immune to eyelid blink collapse)."""
        iris = landmarks[iris_idx]
        c_a = landmarks[corner_a_idx]
        c_b = landmarks[corner_b_idx]

        mid_x = (c_a.x + c_b.x) * 0.5
        mid_y = (c_a.y + c_b.y) * 0.5
        eye_width = max(1e-4, abs(c_b.x - c_a.x))

        dx = (iris.x - mid_x) / eye_width
        dy = (iris.y - mid_y) / eye_width
        return dx, dy, mid_x, mid_y

    def _compute_gaze(
        self,
        landmarks: list,
        left_blink: float,
        right_blink: float,
    ) -> tuple[float, float]:
        if len(landmarks) <= _LEFT_IRIS_CENTER:
            return 0.5, 0.5

        r_dx, r_dy, r_mx, r_my = self._eye_corner_offset(
            landmarks,
            _RIGHT_IRIS_CENTER,
            _RIGHT_EYE_OUTER,
            _RIGHT_EYE_INNER,
        )
        l_dx, l_dy, l_mx, l_my = self._eye_corner_offset(
            landmarks,
            _LEFT_IRIS_CENTER,
            _LEFT_EYE_INNER,
            _LEFT_EYE_OUTER,
        )

        # Prefer the open eye if one eye is closing/winking so eyelid motion cannot skew gaze
        r_open = right_blink < _SINGLE_EYE_OPEN_CUTOFF
        l_open = left_blink < _SINGLE_EYE_OPEN_CUTOFF

        if r_open and not l_open:
            dx, dy = r_dx, r_dy
        elif l_open and not r_open:
            dx, dy = l_dx, l_dy
        else:
            dx = (r_dx + l_dx) * 0.5
            dy = (r_dy + l_dy) * 0.5

        head_x = ((r_mx + l_mx) * 0.5) - 0.5
        head_y = ((r_my + l_my) * 0.5) - 0.5

        gaze_x = 0.5 + (_X_IRIS_GAIN * dx) + (_X_HEAD_GAIN * head_x)
        gaze_y = 0.5 + (_Y_IRIS_GAIN * dy) + (_Y_HEAD_GAIN * head_y)
        return gaze_x, gaze_y

    @staticmethod
    def _draw_debug_overlay(rgb_frame: np.ndarray, landmarks: list) -> np.ndarray:
        h, w, _ = rgb_frame.shape
        if len(landmarks) > _LEFT_IRIS_CENTER:
            for idx in (_RIGHT_IRIS_CENTER, _LEFT_IRIS_CENTER):
                lm = landmarks[idx]
                cx, cy = int(lm.x * w), int(lm.y * h)
                cv2.circle(rgb_frame, (cx, cy), 4, (56, 189, 248), -1)
                cv2.circle(rgb_frame, (cx, cy), 8, (56, 189, 248), 1)
            for idx in (
                _RIGHT_EYE_OUTER,
                _RIGHT_EYE_INNER,
                _RIGHT_EYE_TOP,
                _RIGHT_EYE_BOTTOM,
                _LEFT_EYE_INNER,
                _LEFT_EYE_OUTER,
                _LEFT_EYE_TOP,
                _LEFT_EYE_BOTTOM,
            ):
                lm = landmarks[idx]
                cv2.circle(rgb_frame, (int(lm.x * w), int(lm.y * h)), 2, (167, 243, 208), -1)
        return rgb_frame
