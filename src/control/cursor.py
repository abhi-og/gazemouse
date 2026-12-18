"""Cursor mapping, smoothing, deadzone, and PyAutoGUI OS cursor execution."""

from __future__ import annotations

from typing import Optional

import pyautogui

from src.config import AppConfig

# Always keep PyAutoGUI failsafe enabled (moving cursor to corner aborts if needed)
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0


class CursorController:
    """Maps normalized gaze coordinates (0..1, 0..1) to smooth OS cursor movement."""

    def __init__(self) -> None:
        self._smooth_x: Optional[float] = None
        self._smooth_y: Optional[float] = None
        self._neutral_x: float = 0.5
        self._neutral_y: float = 0.5

    def reset(self) -> None:
        """Reset smoothing state."""
        self._smooth_x = None
        self._smooth_y = None

    def recenter(self, gaze_x: float, gaze_y: float) -> None:
        """Set current gaze position as the neutral center (0.5, 0.5)."""
        self._neutral_x = gaze_x
        self._neutral_y = gaze_y
        self._smooth_x = 0.5
        self._smooth_y = 0.5

    def map_gaze_to_normalized_screen(
        self,
        gaze_x: float,
        gaze_y: float,
        config: AppConfig,
    ) -> tuple[float, float]:
        """Apply sensitivity gain around neutral center, deadzone, and EMA smoothing."""
        dx = (gaze_x - self._neutral_x) * config.sensitivity
        dy = (gaze_y - self._neutral_y) * config.sensitivity

        target_x = max(0.02, min(0.98, 0.5 + dx))
        target_y = max(0.02, min(0.98, 0.5 + dy))

        if self._smooth_x is None or self._smooth_y is None:
            self._smooth_x = target_x
            self._smooth_y = target_y
            return self._smooth_x, self._smooth_y

        # Deadzone suppresses micro-jitter when gaze is steady
        if abs(target_x - self._smooth_x) < config.deadzone:
            target_x = self._smooth_x
        if abs(target_y - self._smooth_y) < config.deadzone:
            target_y = self._smooth_y

        alpha = config.smoothing
        self._smooth_x = self._smooth_x + alpha * (target_x - self._smooth_x)
        self._smooth_y = self._smooth_y + alpha * (target_y - self._smooth_y)
        return self._smooth_x, self._smooth_y

    def move_cursor(self, gaze_x: float, gaze_y: float, config: AppConfig) -> tuple[int, int]:
        """Move the real OS mouse cursor using dynamic pyautogui.size()."""
        norm_x, norm_y = self.map_gaze_to_normalized_screen(gaze_x, gaze_y, config)
        screen_w, screen_h = pyautogui.size()
        px = int(round(norm_x * (screen_w - 1)))
        py = int(round(norm_y * (screen_h - 1)))
        # Clamp away from exact (0,0) to avoid accidental failsafe trigger during normal use
        px = max(2, min(screen_w - 3, px))
        py = max(2, min(screen_h - 3, py))
        pyautogui.moveTo(px, py)
        return px, py

    def perform_click(self, button: str) -> None:
        """Perform a left or right mouse click at the current cursor position."""
        if button == "right":
            pyautogui.rightClick()
        else:
            pyautogui.leftClick()
