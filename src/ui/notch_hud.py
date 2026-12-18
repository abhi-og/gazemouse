"""Dynamic-Island style MacBook Notch HUD showing cursor movement direction and clicks."""

from __future__ import annotations

import math
import sys
from typing import Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import QWidget


def _detect_notch_geometry() -> tuple[int, int, int, int, int]:
    """Return (screen_x, screen_w, notch_x, notch_w, notch_h) in logical pixels."""
    if sys.platform == "darwin":
        try:
            import AppKit  # type: ignore

            screen = AppKit.NSScreen.mainScreen()
            if screen is not None:
                frame = screen.frame()
                if hasattr(screen, "auxiliaryTopLeftArea") and hasattr(screen, "auxiliaryTopRightArea"):
                    aux_l = screen.auxiliaryTopLeftArea()
                    aux_r = screen.auxiliaryTopRightArea()
                    safe = screen.safeAreaInsets()
                    left_end = float(aux_l.origin.x + aux_l.size.width)
                    right_start = float(aux_r.origin.x)
                    notch_w = int(round(right_start - left_end))
                    notch_h = int(round(float(safe.top)))
                    if notch_w > 40 and notch_h > 0:
                        return (
                            int(round(frame.origin.x)),
                            int(round(frame.size.width)),
                            int(round(left_end)),
                            notch_w,
                            notch_h,
                        )
                return int(round(frame.origin.x)), int(round(frame.size.width)), 0, 0, 0
        except Exception:
            pass

    primary = QGuiApplication.primaryScreen()
    if primary is not None:
        g = primary.geometry()
        return g.x(), g.width(), 0, 0, 0
    return 0, 1440, 0, 0, 0


def _direction_label(dx: float, dy: float) -> str:
    """Return concise 8-way direction label for a screen-space vector."""
    angle_deg = math.degrees(math.atan2(dy, dx))
    # Screen Y increases downward: -90 is UP, 0 is RIGHT, +90 is DOWN, +-180 is LEFT
    if -22.5 <= angle_deg < 22.5:
        return "RIGHT"
    if 22.5 <= angle_deg < 67.5:
        return "DN-R"
    if 67.5 <= angle_deg < 112.5:
        return "DOWN"
    if 112.5 <= angle_deg < 157.5:
        return "DN-L"
    if angle_deg >= 157.5 or angle_deg < -157.5:
        return "LEFT"
    if -157.5 <= angle_deg < -112.5:
        return "UP-L"
    if -112.5 <= angle_deg < -67.5:
        return "UP"
    return "UP-R"


class NotchHUD(QWidget):
    """Non-intrusive, click-through overlay hugging the MacBook notch (or top center)."""

    _WING_W = 104

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._active = False
        self._face_detected = False
        self._click_mode = "wink"

        # Smoothed direction vector (in pixels/frame)
        self._vx = 0.0
        self._vy = 0.0

        # Active click flash ("left" | "right" | None)
        self._last_click: Optional[str] = None
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.timeout.connect(self._clear_click)

        # Idle decay timer so arrow settles back to dot when gaze pauses
        self._decay_timer = QTimer(self)
        self._decay_timer.setInterval(70)
        self._decay_timer.timeout.connect(self._decay_direction)

        self._notch_w = 0
        self._hud_x = 0
        self._hud_y = 0
        self._reposition()

    def _reposition(self) -> None:
        screen_x, screen_w, notch_x, notch_w, notch_h = _detect_notch_geometry()
        if notch_w > 0:
            self._notch_w = notch_w
            total_w = notch_w + 2 * self._WING_W
            total_h = max(32, notch_h + 2)
            self._hud_x = notch_x - self._WING_W
            self._hud_y = 0
        else:
            self._notch_w = 0
            total_w = 2 * self._WING_W
            total_h = 32
            self._hud_x = screen_x + (screen_w - total_w) // 2
            self._hud_y = 6

        self.setFixedSize(total_w, total_h)
        self.move(self._hud_x, self._hud_y)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._reposition()
        self._apply_macos_notch_window_level()
        self._decay_timer.start()

    def hideEvent(self, event) -> None:
        self._decay_timer.stop()
        super().hideEvent(event)

    def _apply_macos_notch_window_level(self) -> None:
        """Keep HUD above the macOS menu bar & click-through at y = 0."""
        if sys.platform != "darwin":
            return
        try:
            import AppKit  # type: ignore
            import objc  # type: ignore

            ns_view = objc.objc_object(c_void_p=int(self.winId()))
            ns_win = ns_view.window()
            if ns_win is None:
                return
            ns_win.setLevel_(AppKit.NSPopUpMenuWindowLevel)
            ns_win.setIgnoresMouseEvents_(True)
            ns_win.setCollectionBehavior_(
                AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
                | AppKit.NSWindowCollectionBehaviorStationary
                | AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary
            )
            screen = AppKit.NSScreen.mainScreen()
            if screen is not None:
                frame = screen.frame()
                top_y = float(frame.origin.y + frame.size.height) - float(self._hud_y)
                ns_win.setFrameTopLeftPoint_(AppKit.NSPoint(float(self._hud_x), top_y))
        except Exception:
            pass

    def set_state(self, active: bool, face_detected: bool, click_mode: str) -> None:
        changed = (
            active != self._active
            or face_detected != self._face_detected
            or click_mode != self._click_mode
        )
        self._active = active
        self._face_detected = face_detected
        self._click_mode = click_mode
        if not active:
            self._vx = 0.0
            self._vy = 0.0
        if changed:
            self.update()

    def update_direction(self, dx: float, dy: float) -> None:
        """Update smoothed cursor velocity vector for the arrow indicator."""
        self._vx = 0.55 * self._vx + 0.45 * dx
        self._vy = 0.55 * self._vy + 0.45 * dy
        self.update()

    def show_click(self, button: str) -> None:
        """Flash Left or Right click badge in the right notch wing."""
        self._last_click = button
        self._click_timer.start(750)
        self.update()

    def _clear_click(self) -> None:
        self._last_click = None
        self.update()

    def _decay_direction(self) -> None:
        if abs(self._vx) > 0.05 or abs(self._vy) > 0.05:
            self._vx *= 0.65
            self._vy *= 0.65
            if abs(self._vx) <= 0.15 and abs(self._vy) <= 0.15:
                self._vx = 0.0
                self._vy = 0.0
            self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w = float(self.width())
        h = float(self.height())

        # Background pill (square top when hugging notch at y=0, rounded bottom)
        path = QPainterPath()
        r = 11.0
        if self._notch_w > 0:
            path.moveTo(0, 0)
            path.lineTo(w, 0)
            path.lineTo(w, h - r)
            path.quadTo(w, h, w - r, h)
            path.lineTo(r, h)
            path.quadTo(0, h, 0, h - r)
            path.closeSubpath()
        else:
            path.addRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), r, r)

        painter.fillPath(path, QColor(10, 10, 12, 242))
        painter.setPen(QPen(QColor(52, 52, 60, 210), 1.0))
        painter.drawPath(path)

        # Left wing rect & Right wing rect (avoiding physical center notch)
        left_rect = QRectF(8, 0, self._WING_W - 12, h)
        right_x = float(self._WING_W + self._notch_w + 4)
        right_rect = QRectF(right_x, 0, self._WING_W - 12, h)

        self._paint_direction_wing(painter, left_rect)
        self._paint_click_wing(painter, right_rect)

    def _paint_direction_wing(self, painter: QPainter, rect: QRectF) -> None:
        # Status dot on far left
        if self._active and self._face_detected:
            dot_color = QColor("#30D158")
        elif self._active:
            dot_color = QColor("#FF453A")
        else:
            dot_color = QColor("#FF9F0A")

        dot_cy = rect.center().y()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(dot_color)
        painter.drawEllipse(QPointF(rect.left() + 5, dot_cy), 3.5, 3.5)

        mag = math.hypot(self._vx, self._vy)
        arrow_cx = rect.left() + 25
        arrow_cy = dot_cy

        font = QFont(".AppleSystemUIFont", 10, QFont.Weight.DemiBold)
        painter.setFont(font)

        if self._active and mag > 0.8:
            angle = math.atan2(self._vy, self._vx)
            self._draw_arrow(painter, arrow_cx, arrow_cy, angle, QColor("#38BDF8"))
            label = _direction_label(self._vx, self._vy)
            painter.setPen(QColor("#F4F4F5"))
        else:
            # Steady dot when idle/paused
            painter.setBrush(QColor(161, 161, 170, 180))
            painter.drawEllipse(QPointF(arrow_cx, arrow_cy), 2.5, 2.5)
            label = "HOLD" if self._active else "PAUSED"
            painter.setPen(QColor("#A1A1AA"))

        text_rect = QRectF(arrow_cx + 12, rect.top(), rect.right() - (arrow_cx + 12), rect.height())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label)

    @staticmethod
    def _draw_arrow(
        painter: QPainter,
        cx: float,
        cy: float,
        angle_rad: float,
        color: QColor,
    ) -> None:
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(math.degrees(angle_rad))

        pen = QPen(color, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.drawLine(QPointF(-6.5, 0), QPointF(5.5, 0))

        head = QPolygonF([QPointF(7.0, 0), QPointF(1.5, -4.2), QPointF(1.5, 4.2)])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPolygon(head)
        painter.restore()

    def _paint_click_wing(self, painter: QPainter, rect: QRectF) -> None:
        font = QFont(".AppleSystemUIFont", 10, QFont.Weight.Bold)
        painter.setFont(font)

        if self._last_click in ("left", "right"):
            is_left = self._last_click == "left"
            pill_color = QColor("#0A84FF") if is_left else QColor("#BF5AF2")
            text = "L CLICK" if is_left else "R CLICK"
            pill_rect = QRectF(rect.left() + 4, rect.center().y() - 10, rect.width() - 8, 20)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(pill_color)
            painter.drawRoundedRect(pill_rect, 6, 6)
            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, text)
        else:
            mode_label = "BLINK" if self._click_mode == "blink_timing" else "WINK"
            painter.setPen(QColor("#8E8E93"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, mode_label)
