"""Interactive 4-step First-Launch User Guide with live permissions & click tester."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.config import AppConfig
from src.platform.base import PlatformAdapter
from src.ui.theme import get_palette


class GuideDialog(QDialog):
    """4-screen onboarding guide accessible on first launch or via '?' button."""

    startup_preference_changed = pyqtSignal(bool)  # True = show on startup
    test_mode_changed = pyqtSignal(str)  # "wink" or "blink_timing"
    camera_authorized = pyqtSignal()

    def __init__(
        self,
        config: AppConfig,
        platform: PlatformAdapter,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Welcome to GazeMouse")
        self.setMinimumSize(520, 460)
        self._config = config
        self._platform = platform

        self._click_clear_timer = QTimer(self)
        self._click_clear_timer.setSingleShot(True)
        self._click_clear_timer.timeout.connect(self._clear_click_feedback)

        self._build_ui()
        self._refresh_permissions()
        self._update_nav()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(14)

        # Step dots header
        self._step_header = QLabel("Step 1 of 4")
        self._step_header.setObjectName("Muted")
        root.addWidget(self._step_header)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_step_1_permissions())
        self._stack.addWidget(self._build_step_2_cursor())
        self._stack.addWidget(self._build_step_3_clicking())
        self._stack.addWidget(self._build_step_4_tips())
        root.addWidget(self._stack, stretch=1)

        # Footer
        footer = QHBoxLayout()
        self._chk_dont_show = QCheckBox("Don't show on startup")
        self._chk_dont_show.setChecked(not self._config.show_guide_on_startup)
        self._chk_dont_show.toggled.connect(
            lambda checked: self.startup_preference_changed.emit(not checked)
        )

        self._btn_back = QPushButton("Back")
        self._btn_back.clicked.connect(self._go_back)

        self._btn_next = QPushButton("Next")
        self._btn_next.setObjectName("PrimaryButton")
        self._btn_next.clicked.connect(self._go_next)

        footer.addWidget(self._chk_dont_show)
        footer.addStretch()
        footer.addWidget(self._btn_back)
        footer.addWidget(self._btn_next)
        root.addLayout(footer)

    # --- Step 1: Welcome & Permissions ---
    def _build_step_1_permissions(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        title = QLabel("Welcome to GazeMouse")
        title.setObjectName("Title")
        lay.addWidget(title)

        intro = QLabel(
            "Control your macOS cursor hands-free using your webcam and eye movement. "
            "Before you begin, macOS requires two privacy permissions:"
        )
        intro.setWordWrap(True)
        lay.addWidget(intro)

        # Camera permission card
        cam_card = QFrame()
        cam_card.setObjectName("Card")
        cam_lay = QHBoxLayout(cam_card)
        cam_lay.setContentsMargins(14, 12, 14, 12)
        cam_info = QVBoxLayout()
        cam_t = QLabel("1. Camera Access")
        cam_t.setObjectName("SectionTitle")
        self._lbl_cam_status = QLabel("Checking...")
        self._lbl_cam_status.setObjectName("Muted")
        cam_info.addWidget(cam_t)
        cam_info.addWidget(self._lbl_cam_status)
        btn_cam = QPushButton("Open Camera Settings")
        btn_cam.clicked.connect(self._platform.open_camera_settings)
        cam_lay.addLayout(cam_info, stretch=1)
        cam_lay.addWidget(btn_cam)
        lay.addWidget(cam_card)

        # Accessibility permission card
        ax_card = QFrame()
        ax_card.setObjectName("Card")
        ax_lay = QHBoxLayout(ax_card)
        ax_lay.setContentsMargins(14, 12, 14, 12)
        ax_info = QVBoxLayout()
        ax_t = QLabel("2. Accessibility Access")
        ax_t.setObjectName("SectionTitle")
        self._lbl_ax_status = QLabel("Checking...")
        self._lbl_ax_status.setObjectName("Muted")
        ax_info.addWidget(ax_t)
        ax_info.addWidget(self._lbl_ax_status)
        btn_ax = QPushButton("Open Accessibility Settings")
        btn_ax.clicked.connect(self._platform.open_accessibility_settings)
        ax_lay.addLayout(ax_info, stretch=1)
        ax_lay.addWidget(btn_ax)
        lay.addWidget(ax_card)

        refresh_row = QHBoxLayout()
        btn_refresh = QPushButton("Refresh Permission Status")
        btn_refresh.clicked.connect(self._refresh_permissions)
        refresh_row.addWidget(btn_refresh)
        refresh_row.addStretch()
        lay.addLayout(refresh_row)
        lay.addStretch()
        return page

    # --- Step 2: Cursor Movement ---
    def _build_step_2_cursor(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        title = QLabel("How Cursor Movement Works")
        title.setObjectName("Title")
        lay.addWidget(title)

        card = QFrame()
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 14, 16, 14)
        c_lay.setSpacing(10)

        points = [
            ("Sit Centered", "Position yourself comfortably in front of your MacBook camera at arm's length."),
            ("Look Naturally", "Move your eyes smoothly toward where you want the cursor to go. Use Recenter on the dashboard if you shift posture."),
            (
                "Pause Anytime",
                f"Press {self._config.pause_hotkey} (or click Pause) whenever you want to look away, read, or use your trackpad normally.",
            ),
            ("Built-in Failsafe", "Slamming the cursor to any extreme screen corner automatically pauses PyAutoGUI for safety."),
        ]
        for heading, desc in points:
            h = QLabel(heading)
            h.setObjectName("SectionTitle")
            d = QLabel(desc)
            d.setObjectName("Muted")
            d.setWordWrap(True)
            c_lay.addWidget(h)
            c_lay.addWidget(d)

        lay.addWidget(card)
        lay.addStretch()
        return page

    # --- Step 3: Click Modes + Live "Try it" Test Area ---
    def _build_step_3_clicking(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        title = QLabel("How to Click (Both Modes)")
        title.setObjectName("Title")
        lay.addWidget(title)

        # Two mode summary cards side by side
        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)

        wink_card = QFrame()
        wink_card.setObjectName("Card")
        wl = QVBoxLayout(wink_card)
        wl.setContentsMargins(12, 10, 12, 10)
        wl.setSpacing(4)
        wt = QLabel("Mode A: Wink Mode")
        wt.setObjectName("SectionTitle")
        wl.addWidget(wt)
        w_body = QLabel(
            "• Left Wink → Left Click\n"
            "• Right Wink → Right Click\n"
            "• Normal Blink → Ignored"
        )
        w_body.setObjectName("Muted")
        wl.addWidget(w_body)

        blink_card = QFrame()
        blink_card.setObjectName("Card")
        bl = QVBoxLayout(blink_card)
        bl.setContentsMargins(12, 10, 12, 10)
        bl.setSpacing(4)
        bt = QLabel("Mode B: Blink Timing")
        bt.setObjectName("SectionTitle")
        bl.addWidget(bt)
        b_body = QLabel(
            "• Quick Double-Blink → Left Click\n"
            "• Long Blink (0.5–0.8s) → Right Click\n"
            "• Single Blink → Ignored"
        )
        b_body.setObjectName("Muted")
        bl.addWidget(b_body)

        cards_row.addWidget(wink_card)
        cards_row.addWidget(blink_card)
        lay.addLayout(cards_row)

        # Live "Try it" test area
        try_card = QFrame()
        try_card.setObjectName("SubCard")
        tl = QVBoxLayout(try_card)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.setSpacing(8)

        try_top = QHBoxLayout()
        try_lbl = QLabel("Try It Live (Cursor stays paused while testing)")
        try_lbl.setObjectName("SectionTitle")
        try_top.addWidget(try_lbl)
        try_top.addStretch()

        self._try_wink = QRadioButton("Wink")
        self._try_blink = QRadioButton("Blink Timing")
        if self._config.click_mode == "blink_timing":
            self._try_blink.setChecked(True)
        else:
            self._try_wink.setChecked(True)
        self._try_wink.toggled.connect(self._on_try_mode_changed)
        try_top.addWidget(self._try_wink)
        try_top.addWidget(self._try_blink)
        tl.addLayout(try_top)

        state_row = QHBoxLayout()
        self._lbl_eye_state = QLabel("Eye State: Waiting for camera...")
        self._lbl_click_event = QLabel("No click yet")
        self._lbl_click_event.setObjectName("ModeBadge")
        state_row.addWidget(self._lbl_eye_state)
        state_row.addStretch()
        state_row.addWidget(self._lbl_click_event)
        tl.addLayout(state_row)

        bars_row = QHBoxLayout()
        l_box = QVBoxLayout()
        l_lbl = QLabel("Left Eye Blink")
        l_lbl.setObjectName("Muted")
        self._bar_left = QProgressBar()
        self._bar_left.setRange(0, 100)
        self._bar_left.setTextVisible(False)
        l_box.addWidget(l_lbl)
        l_box.addWidget(self._bar_left)

        r_box = QVBoxLayout()
        r_lbl = QLabel("Right Eye Blink")
        r_lbl.setObjectName("Muted")
        self._bar_right = QProgressBar()
        self._bar_right.setRange(0, 100)
        self._bar_right.setTextVisible(False)
        r_box.addWidget(r_lbl)
        r_box.addWidget(self._bar_right)

        bars_row.addLayout(l_box)
        bars_row.addLayout(r_box)
        tl.addLayout(bars_row)

        lay.addWidget(try_card)
        lay.addStretch()
        return page

    # --- Step 4: Quick Tips ---
    def _build_step_4_tips(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        title = QLabel("Quick Tips for Best Accuracy")
        title.setObjectName("Title")
        lay.addWidget(title)

        card = QFrame()
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 14, 16, 14)
        c_lay.setSpacing(10)

        tips = [
            ("Even Lighting", "Face a soft light source and avoid strong backlighting behind you."),
            ("Avoid Accidental Clicks", "If clicks fire too easily, raise the Blink Closed Threshold or Click Cooldown in Settings."),
            ("Switch Modes Anytime", "Click the Settings icon on the dashboard to switch between Wink Mode and Blink Timing."),
            ("Continuity Camera", "If your iPhone camera activates instead of your MacBook webcam, change Camera Index in Settings."),
        ]
        for heading, desc in tips:
            h = QLabel(heading)
            h.setObjectName("SectionTitle")
            d = QLabel(desc)
            d.setObjectName("Muted")
            d.setWordWrap(True)
            c_lay.addWidget(h)
            c_lay.addWidget(d)

        lay.addWidget(card)
        lay.addStretch()
        return page

    def _on_try_mode_changed(self) -> None:
        mode = "blink_timing" if self._try_blink.isChecked() else "wink"
        self.test_mode_changed.emit(mode)

    def update_live_test(
        self,
        face_detected: bool,
        eye_state: str,
        left_blink: float,
        right_blink: float,
    ) -> None:
        """Slot for live eye state updates in Step 3's 'Try it' tester."""
        if not face_detected:
            self._lbl_eye_state.setText("Eye State: No Face Detected")
            self._bar_left.setValue(0)
            self._bar_right.setValue(0)
            return

        pretty = {
            "open": "Eyes Open",
            "left_wink": "Left Wink",
            "right_wink": "Right Wink",
            "both_closed": "Both Eyes Closed",
        }.get(eye_state, eye_state)
        self._lbl_eye_state.setText(f"Eye State: {pretty}")
        self._bar_left.setValue(int(min(100, max(0, left_blink * 100))))
        self._bar_right.setValue(int(min(100, max(0, right_blink * 100))))

    def show_live_click(self, button: str) -> None:
        """Slot for live click feedback in Step 3's 'Try it' tester."""
        p = get_palette()
        label = "Left Click Detected!" if button == "left" else "Right Click Detected!"
        self._lbl_click_event.setText(label)
        self._lbl_click_event.setStyleSheet(
            f"background-color: {p['green_bg']}; color: {p['green']}; "
            "border-radius: 10px; padding: 4px 10px; font-weight: 600;"
        )
        self._click_clear_timer.start(1100)

    def _clear_click_feedback(self) -> None:
        self._lbl_click_event.setText("No click yet")
        self._lbl_click_event.setStyleSheet("")

    def _refresh_permissions(self) -> None:
        status = self._platform.check_permissions()
        p = get_palette()

        if status.camera_granted is True:
            self._lbl_cam_status.setText("● Granted")
            self._lbl_cam_status.setStyleSheet(f"color: {p['green']}; font-weight: 500; background: transparent;")
            self.camera_authorized.emit()
        elif status.camera_granted is False:
            self._lbl_cam_status.setText(f"● {status.camera_detail}")
            self._lbl_cam_status.setStyleSheet(f"color: {p['amber']}; background: transparent;")
        else:
            self._lbl_cam_status.setText(status.camera_detail)
            self._lbl_cam_status.setStyleSheet("")

        if status.accessibility_granted is True:
            self._lbl_ax_status.setText("● Granted")
            self._lbl_ax_status.setStyleSheet(f"color: {p['green']}; font-weight: 500; background: transparent;")
        elif status.accessibility_granted is False:
            self._lbl_ax_status.setText(f"● {status.accessibility_detail}")
            self._lbl_ax_status.setStyleSheet(f"color: {p['amber']}; background: transparent;")
        else:
            self._lbl_ax_status.setText(status.accessibility_detail)
            self._lbl_ax_status.setStyleSheet("")

    def _go_back(self) -> None:
        idx = self._stack.currentIndex()
        if idx > 0:
            self._stack.setCurrentIndex(idx - 1)
            self._update_nav()

    def _go_next(self) -> None:
        idx = self._stack.currentIndex()
        if idx < self._stack.count() - 1:
            self._stack.setCurrentIndex(idx + 1)
            self._update_nav()
        else:
            self.accept()

    def _update_nav(self) -> None:
        idx = self._stack.currentIndex()
        total = self._stack.count()
        self._step_header.setText(f"Step {idx + 1} of {total}")
        self._btn_back.setVisible(idx > 0)
        self._btn_next.setText("Get Started" if idx == total - 1 else "Next")
