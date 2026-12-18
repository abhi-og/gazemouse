"""Compact, minimalist Main Dashboard window for GazeMouse."""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

import numpy as np
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.config import AppConfig, load_config, save_config
from src.platform import get_platform_adapter
from src.ui.guide_dialog import GuideDialog
from src.ui.notch_hud import NotchHUD
from src.ui.settings_dialog import SettingsDialog
from src.ui.theme import get_palette
from src.vision.camera import TrackingWorker


class MainWindow(QMainWindow):
    """Minimalist GazeMouse dashboard."""

    _hotkey_signal = pyqtSignal()
    _camera_perm_signal = pyqtSignal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("GazeMouse")
        self.setFixedWidth(360)

        self._config: AppConfig = load_config()
        self._platform = get_platform_adapter()
        self._face_detected = False
        self._guide_dialog: Optional[GuideDialog] = None

        self._worker = TrackingWorker(self._config)
        self._worker.status_updated.connect(self._on_status_updated)
        self._worker.frame_processed.connect(self._on_frame_processed)
        self._worker.direction_updated.connect(self._on_direction_updated)
        self._worker.click_triggered.connect(self._on_click_triggered)
        self._worker.error_occurred.connect(self._on_worker_error)

        self._notch_hud = NotchHUD()

        self._hotkey_signal.connect(self._toggle_tracking)
        self._camera_perm_signal.connect(self._on_camera_permission_result)

        self._build_ui()
        self._sync_ui_state()
        self._register_hotkey()
        if self._config.show_notch_hud:
            self._notch_hud.show()

        self._worker.set_emit_preview(self._config.show_preview_on_startup)
        QTimer.singleShot(
            50,
            lambda: self._platform.request_camera_permission(
                lambda granted: self._camera_perm_signal.emit(granted)
            ),
        )

        if self._config.show_guide_on_startup:
            QTimer.singleShot(250, self._open_guide)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 16, 18, 18)
        root.setSpacing(12)

        # --- Top Bar ---
        header = QHBoxLayout()
        title = QLabel("GazeMouse")
        title.setObjectName("Title")

        self._btn_preview = QPushButton("Preview")
        self._btn_preview.setObjectName("IconButton")
        self._btn_preview.setCheckable(True)
        self._btn_preview.setChecked(self._config.show_preview_on_startup)
        self._btn_preview.setToolTip("Toggle mini webcam preview")
        self._btn_preview.toggled.connect(self._on_preview_toggled)

        btn_settings = QPushButton("⚙")
        btn_settings.setObjectName("IconButton")
        btn_settings.setToolTip("Settings")
        btn_settings.clicked.connect(self._open_settings)

        btn_guide = QPushButton("?")
        btn_guide.setObjectName("IconButton")
        btn_guide.setToolTip("User Guide")
        btn_guide.clicked.connect(self._open_guide)

        header.addWidget(title)
        header.addStretch()
        header.addWidget(self._btn_preview)
        header.addWidget(btn_settings)
        header.addWidget(btn_guide)
        root.addLayout(header)

        # --- Status Card ---
        card = QFrame()
        card.setObjectName("Card")
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(16, 14, 16, 14)
        card_lay.setSpacing(10)

        badges_row = QHBoxLayout()
        self._lbl_status = QLabel("● Paused")
        self._lbl_mode = QLabel()
        self._lbl_mode.setObjectName("ModeBadge")
        badges_row.addWidget(self._lbl_status)
        badges_row.addStretch()
        badges_row.addWidget(self._lbl_mode)
        card_lay.addLayout(badges_row)

        self._btn_toggle = QPushButton("Start Tracking")
        self._btn_toggle.setObjectName("PrimaryButton")
        self._btn_toggle.clicked.connect(self._toggle_tracking)
        card_lay.addWidget(self._btn_toggle)

        sub_row = QHBoxLayout()
        self._lbl_hotkey = QLabel()
        self._lbl_hotkey.setObjectName("Muted")
        btn_recenter = QPushButton("Recenter")
        btn_recenter.setObjectName("LinkButton")
        btn_recenter.setToolTip("Set current gaze as screen center")
        btn_recenter.clicked.connect(self._worker.request_recenter)
        sub_row.addWidget(self._lbl_hotkey)
        sub_row.addStretch()
        sub_row.addWidget(btn_recenter)
        card_lay.addLayout(sub_row)

        root.addWidget(card)

        # --- Optional Mini Webcam Preview ---
        self._preview_container = QFrame()
        self._preview_container.setObjectName("Card")
        prev_lay = QVBoxLayout(self._preview_container)
        prev_lay.setContentsMargins(10, 10, 10, 10)
        prev_lay.setSpacing(6)

        self._lbl_video = QLabel("Starting camera...")
        self._lbl_video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_video.setFixedSize(304, 171)
        self._lbl_video.setStyleSheet("border-radius: 8px; background-color: #000000; color: #888888;")

        self._chk_debug = QCheckBox("Show landmark overlay")
        self._chk_debug.setChecked(self._config.show_debug_overlay)
        self._chk_debug.toggled.connect(self._on_debug_toggled)

        prev_lay.addWidget(self._lbl_video, alignment=Qt.AlignmentFlag.AlignCenter)
        prev_lay.addWidget(self._chk_debug)

        self._preview_container.setVisible(self._config.show_preview_on_startup)
        root.addWidget(self._preview_container)

        self.adjustSize()

    def _register_hotkey(self) -> None:
        self._platform.register_hotkey(
            self._config.pause_hotkey,
            lambda: self._hotkey_signal.emit(),
        )

    def _sync_ui_state(self) -> None:
        p = get_palette()
        active = self._worker.is_tracking_active()

        if active and not self._face_detected:
            self._lbl_status.setText("● No Face Detected")
            self._lbl_status.setStyleSheet(
                f"background-color: {p['red_bg']}; color: {p['red']}; "
                "border-radius: 10px; padding: 4px 10px; font-weight: 600; font-size: 12px;"
            )
        elif active:
            self._lbl_status.setText("● Active")
            self._lbl_status.setStyleSheet(
                f"background-color: {p['green_bg']}; color: {p['green']}; "
                "border-radius: 10px; padding: 4px 10px; font-weight: 600; font-size: 12px;"
            )
        else:
            self._lbl_status.setText("● Paused")
            self._lbl_status.setStyleSheet(
                f"background-color: {p['amber_bg']}; color: {p['amber']}; "
                "border-radius: 10px; padding: 4px 10px; font-weight: 600; font-size: 12px;"
            )

        self._btn_toggle.setText("Pause Tracking" if active else "Start Tracking")
        mode_text = "Blink Timing" if self._config.click_mode == "blink_timing" else "Wink Mode"
        self._lbl_mode.setText(mode_text)
        self._lbl_hotkey.setText(f"Hotkey: {self._config.pause_hotkey}")
        self._notch_hud.set_state(active, self._face_detected, self._config.click_mode)

    def _on_camera_permission_result(self, granted: bool) -> None:
        if granted and not self._worker.isRunning():
            self._worker.start()

    def _toggle_tracking(self) -> None:
        if not self._worker.isRunning():
            perms = self._platform.check_permissions()
            if perms.camera_granted is True:
                self._worker.start()
            else:
                QMessageBox.information(
                    self,
                    "Camera Permission Needed",
                    "Please enable Camera access for Terminal/GazeMouse in "
                    "System Settings > Privacy & Security > Camera, then restart GazeMouse.",
                )
                self._platform.open_camera_settings()
                return
        next_state = not self._worker.is_tracking_active()
        self._worker.set_tracking_active(next_state)
        self._sync_ui_state()

    def _on_preview_toggled(self, checked: bool) -> None:
        self._config.show_preview_on_startup = checked
        save_config(self._config)
        self._preview_container.setVisible(checked)
        self._worker.set_emit_preview(checked)
        if checked and not self._worker.isRunning():
            perms = self._platform.check_permissions()
            if perms.camera_granted is True:
                self._worker.start()
            else:
                self._lbl_video.setText("Camera permission needed")
        self.adjustSize()

    def _on_debug_toggled(self, checked: bool) -> None:
        self._config.show_debug_overlay = checked
        save_config(self._config)
        self._worker.update_config(replace(self._config))

    def _on_status_updated(
        self,
        face_detected: bool,
        _eye_state: str,
        _left_blink: float,
        _right_blink: float,
    ) -> None:
        if face_detected != self._face_detected:
            self._face_detected = face_detected
            self._sync_ui_state()

    def _on_direction_updated(self, dx: float, dy: float) -> None:
        if self._config.show_notch_hud:
            self._notch_hud.update_direction(dx, dy)

    def _on_click_triggered(self, button: str) -> None:
        if self._config.show_notch_hud:
            self._notch_hud.show_click(button)

    def _on_frame_processed(self, rgb_frame: np.ndarray) -> None:
        if not self._preview_container.isVisible():
            return
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qimg = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            self._lbl_video.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._lbl_video.setPixmap(pix)

    def _on_worker_error(self, message: str) -> None:
        self._sync_ui_state()
        QMessageBox.warning(self, "GazeMouse", message)

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self._config, self)
        dlg.config_saved.connect(self._apply_new_config)
        dlg.exec()

    def _apply_new_config(self, new_cfg: AppConfig) -> None:
        hotkey_changed = new_cfg.pause_hotkey != self._config.pause_hotkey
        camera_changed = new_cfg.camera_index != self._config.camera_index
        self._config = new_cfg
        save_config(self._config)
        self._worker.update_config(replace(self._config))
        if camera_changed and not self._worker.isRunning():
            perms = self._platform.check_permissions()
            if perms.camera_granted is True:
                self._worker.start()
        if hotkey_changed:
            self._register_hotkey()
        if self._config.show_notch_hud:
            self._notch_hud.show()
        else:
            self._notch_hud.hide()
        self._sync_ui_state()

    def _open_guide(self) -> None:
        if self._guide_dialog is not None and self._guide_dialog.isVisible():
            self._guide_dialog.raise_()
            self._guide_dialog.activateWindow()
            return

        # Pause cursor movement while onboarding/testing so user can click safely
        if self._worker.is_tracking_active():
            self._worker.set_tracking_active(False)
            self._sync_ui_state()

        dlg = GuideDialog(self._config, self._platform, self)
        dlg.startup_preference_changed.connect(self._on_guide_startup_pref)
        dlg.test_mode_changed.connect(self._on_guide_test_mode)
        dlg.camera_authorized.connect(lambda: self._on_camera_permission_result(True))
        self._worker.status_updated.connect(dlg.update_live_test)
        self._worker.click_triggered.connect(dlg.show_live_click)
        self._guide_dialog = dlg
        dlg.exec()

        try:
            self._worker.status_updated.disconnect(dlg.update_live_test)
            self._worker.click_triggered.disconnect(dlg.show_live_click)
        except TypeError:
            pass
        self._guide_dialog = None

    def _on_guide_startup_pref(self, show_on_startup: bool) -> None:
        self._config.show_guide_on_startup = show_on_startup
        save_config(self._config)

    def _on_guide_test_mode(self, mode: str) -> None:
        self._config.click_mode = mode
        save_config(self._config)
        self._worker.update_config(replace(self._config))
        self._sync_ui_state()

    def closeEvent(self, event) -> None:
        self._platform.unregister_hotkey()
        self._notch_hud.close()
        self._worker.stop()
        super().closeEvent(event)
