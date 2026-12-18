"""Minimalist Settings dialog for GazeMouse."""

from __future__ import annotations

from dataclasses import replace

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QSlider,
    QVBoxLayout,
)

from src.config import AVAILABLE_HOTKEYS, AppConfig
from src.vision.camera import list_camera_devices


class SettingsDialog(QDialog):
    """Clean settings modal for click modes, sensitivity, thresholds, camera, and hotkey."""

    config_saved = pyqtSignal(AppConfig)

    def __init__(self, current_config: AppConfig, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("GazeMouse Settings")
        self.setMinimumWidth(440)
        self._draft = replace(current_config)
        self._build_ui()
        self._load_from_draft()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        # --- Click Mode Card ---
        mode_card = QFrame()
        mode_card.setObjectName("Card")
        mode_lay = QVBoxLayout(mode_card)
        mode_lay.setContentsMargins(16, 14, 16, 14)
        mode_lay.setSpacing(8)

        mode_title = QLabel("Click Mode")
        mode_title.setObjectName("SectionTitle")
        mode_lay.addWidget(mode_title)

        self._radio_wink = QRadioButton("Mode A — Left & Right Winks")
        wink_desc = QLabel("Left wink = Left Click  ·  Right wink = Right Click  ·  Normal blink = Ignored")
        wink_desc.setObjectName("Muted")
        wink_desc.setContentsMargins(22, 0, 0, 0)

        self._chk_swap_winks = QCheckBox("Swap Left / Right winks (if webcam mirroring feels inverted)")
        self._chk_swap_winks.setContentsMargins(22, 2, 0, 4)

        self._radio_blink = QRadioButton("Mode B — Blink Timing")
        blink_desc = QLabel("Quick double-blink = Left Click  ·  Long blink (~0.5–0.8s) = Right Click")
        blink_desc.setObjectName("Muted")
        blink_desc.setContentsMargins(22, 0, 0, 0)

        self._radio_wink.toggled.connect(self._on_mode_toggled)

        mode_lay.addWidget(self._radio_wink)
        mode_lay.addWidget(wink_desc)
        mode_lay.addWidget(self._chk_swap_winks)
        mode_lay.addWidget(self._radio_blink)
        mode_lay.addWidget(blink_desc)
        root.addWidget(mode_card)

        # --- Cursor & Blink Tuning Card ---
        tune_card = QFrame()
        tune_card.setObjectName("Card")
        tune_lay = QVBoxLayout(tune_card)
        tune_lay.setContentsMargins(16, 14, 16, 14)
        tune_lay.setSpacing(10)

        tune_title = QLabel("Cursor & Blink Sensitivity")
        tune_title.setObjectName("SectionTitle")
        tune_lay.addWidget(tune_title)

        # Sensitivity (1.0 .. 5.0 -> int 10 .. 50)
        self._lbl_sens = QLabel()
        self._sld_sens = QSlider(Qt.Orientation.Horizontal)
        self._sld_sens.setRange(10, 50)
        self._sld_sens.valueChanged.connect(self._update_slider_labels)
        tune_lay.addLayout(self._labeled_slider("Cursor Sensitivity", self._lbl_sens, self._sld_sens))

        # Smoothing (0.05 .. 0.85 -> int 5 .. 85)
        self._lbl_smooth = QLabel()
        self._sld_smooth = QSlider(Qt.Orientation.Horizontal)
        self._sld_smooth.setRange(5, 85)
        self._sld_smooth.valueChanged.connect(self._update_slider_labels)
        tune_lay.addLayout(self._labeled_slider("Cursor Responsiveness", self._lbl_smooth, self._sld_smooth))

        # Blink threshold (0.25 .. 0.85 -> int 25 .. 85)
        self._lbl_thresh = QLabel()
        self._sld_thresh = QSlider(Qt.Orientation.Horizontal)
        self._sld_thresh.setRange(25, 85)
        self._sld_thresh.valueChanged.connect(self._update_slider_labels)
        tune_lay.addLayout(self._labeled_slider("Blink Closed Threshold", self._lbl_thresh, self._sld_thresh))

        # Click cooldown (200 .. 1500 ms -> int 200 .. 1500)
        self._lbl_cool = QLabel()
        self._sld_cool = QSlider(Qt.Orientation.Horizontal)
        self._sld_cool.setRange(200, 1500)
        self._sld_cool.setSingleStep(50)
        self._sld_cool.valueChanged.connect(self._update_slider_labels)
        tune_lay.addLayout(self._labeled_slider("Click Cooldown", self._lbl_cool, self._sld_cool))

        root.addWidget(tune_card)

        # --- Camera & Hotkey Card ---
        sys_card = QFrame()
        sys_card.setObjectName("Card")
        sys_lay = QVBoxLayout(sys_card)
        sys_lay.setContentsMargins(16, 14, 16, 14)
        sys_lay.setSpacing(10)

        sys_title = QLabel("Camera & Hotkey")
        sys_title.setObjectName("SectionTitle")
        sys_lay.addWidget(sys_title)

        cam_row = QHBoxLayout()
        cam_lbl = QLabel("Camera Index")
        self._cmb_camera = QComboBox()
        devices = list_camera_devices()
        for idx, name in devices:
            self._cmb_camera.addItem(f"{idx}: {name}", idx)
        if self._draft.camera_index >= len(devices):
            self._cmb_camera.addItem(f"{self._draft.camera_index}: Camera {self._draft.camera_index}", self._draft.camera_index)
        cam_row.addWidget(cam_lbl)
        cam_row.addStretch()
        cam_row.addWidget(self._cmb_camera)
        sys_lay.addLayout(cam_row)

        cam_hint = QLabel("Tip: If iPhone Continuity Camera takes index 0, switch to Camera 1.")
        cam_hint.setObjectName("Muted")
        sys_lay.addWidget(cam_hint)

        self._chk_mirror = QCheckBox("Mirror webcam horizontally (recommended)")
        sys_lay.addWidget(self._chk_mirror)

        self._chk_notch_hud = QCheckBox("Show MacBook Notch HUD (direction arrow & clicks)")
        sys_lay.addWidget(self._chk_notch_hud)

        hk_row = QHBoxLayout()
        hk_lbl = QLabel("Global Pause / Resume Hotkey")
        self._cmb_hotkey = QComboBox()
        for hk in AVAILABLE_HOTKEYS:
            self._cmb_hotkey.addItem(hk, hk)
        hk_row.addWidget(hk_lbl)
        hk_row.addStretch()
        hk_row.addWidget(self._cmb_hotkey)
        sys_lay.addLayout(hk_row)

        root.addWidget(sys_card)

        # --- Footer ---
        footer = QHBoxLayout()
        btn_reset = QPushButton("Reset to Defaults")
        btn_reset.clicked.connect(self._on_reset_defaults)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Save")
        btn_save.setObjectName("PrimaryButton")
        btn_save.clicked.connect(self._on_save)

        footer.addWidget(btn_reset)
        footer.addStretch()
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        root.addLayout(footer)

    @staticmethod
    def _labeled_slider(title: str, value_lbl: QLabel, slider: QSlider) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(3)
        top = QHBoxLayout()
        lbl = QLabel(title)
        value_lbl.setObjectName("Muted")
        top.addWidget(lbl)
        top.addStretch()
        top.addWidget(value_lbl)
        box.addLayout(top)
        box.addWidget(slider)
        return box

    def _on_mode_toggled(self) -> None:
        self._chk_swap_winks.setEnabled(self._radio_wink.isChecked())

    def _update_slider_labels(self) -> None:
        self._lbl_sens.setText(f"{self._sld_sens.value() / 10:.1f}x")
        smooth_val = self._sld_smooth.value() / 100
        self._lbl_smooth.setText(f"{smooth_val:.2f}")
        self._lbl_thresh.setText(f"{self._sld_thresh.value() / 100:.2f}")
        self._lbl_cool.setText(f"{self._sld_cool.value()} ms")

    def _load_from_draft(self) -> None:
        if self._draft.click_mode == "blink_timing":
            self._radio_blink.setChecked(True)
        else:
            self._radio_wink.setChecked(True)
        self._chk_swap_winks.setChecked(self._draft.swap_winks)
        self._on_mode_toggled()

        self._sld_sens.setValue(int(round(self._draft.sensitivity * 10)))
        self._sld_smooth.setValue(int(round(self._draft.smoothing * 100)))
        self._sld_thresh.setValue(int(round(self._draft.blink_threshold * 100)))
        self._sld_cool.setValue(int(self._draft.click_cooldown_ms))
        self._update_slider_labels()

        cam_pos = self._cmb_camera.findData(self._draft.camera_index)
        self._cmb_camera.setCurrentIndex(max(0, cam_pos))
        self._chk_mirror.setChecked(self._draft.mirror_camera)
        self._chk_notch_hud.setChecked(self._draft.show_notch_hud)

        hk_pos = self._cmb_hotkey.findData(self._draft.pause_hotkey)
        self._cmb_hotkey.setCurrentIndex(max(0, hk_pos))

    def _on_reset_defaults(self) -> None:
        show_guide = self._draft.show_guide_on_startup
        show_preview = self._draft.show_preview_on_startup
        self._draft = AppConfig(
            show_guide_on_startup=show_guide,
            show_preview_on_startup=show_preview,
        )
        self._load_from_draft()

    def _on_save(self) -> None:
        self._draft.click_mode = "blink_timing" if self._radio_blink.isChecked() else "wink"
        self._draft.swap_winks = self._chk_swap_winks.isChecked()
        self._draft.sensitivity = self._sld_sens.value() / 10.0
        self._draft.smoothing = self._sld_smooth.value() / 100.0
        self._draft.blink_threshold = self._sld_thresh.value() / 100.0
        self._draft.click_cooldown_ms = self._sld_cool.value()
        self._draft.camera_index = int(self._cmb_camera.currentData())
        self._draft.mirror_camera = self._chk_mirror.isChecked()
        self._draft.show_notch_hud = self._chk_notch_hud.isChecked()
        self._draft.pause_hotkey = str(self._cmb_hotkey.currentData())
        self._draft.normalized()
        self.config_saved.emit(self._draft)
        self.accept()
