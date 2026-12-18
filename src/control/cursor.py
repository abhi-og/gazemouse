"""Cursor mapping, smoothing, deadzone, trackpad coexistence, and PyAutoGUI execution."""

from __future__ import annotations

import time
from typing import Optional

import pyautogui

from src.config import AppConfig

# Always keep PyAutoGUI failsafe enabled (moving cursor to corner aborts if needed)
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0


class CursorController:
    """Maps normalized gaze deltas to OS cursor movement while yielding to trackpad/mouse."""

    _TRACKPAD_OVERRIDE_PX = 4
    _TRACKPAD_YIELD_SECONDS = 0.45

    def __init__(self) -> None:
        self._smooth_x: Optional[float] = None
        self._smooth_y: Optional[float] = None
        self._neutral_x: float = 0.5
        self._neutral_y: float = 0.5

        self._prev_norm_x: Optional[float] = None
        self._prev_norm_y: Optional[float] = None
        self._rem_x: float = 0.0
        self._rem_y: float = 0.0
        self._last_cursor_pos: Optional[tuple[int, int]] = None
        self._trackpad_yield_until: float = 0.0
        self.last_step: tuple[int, int] = (0, 0)

    def reset(self) -> None:
        """Reset smoothing and relative tracking state."""
        self._smooth_x = None
        self._smooth_y = None
        self._prev_norm_x = None
        self._prev_norm_y = None
        self._rem_x = 0.0
        self._rem_y = 0.0
        self._last_cursor_pos = None
        self._trackpad_yield_until = 0.0
        self.last_step = (0, 0)

    def sync_anchor(self, gaze_x: float, gaze_y: float, config: AppConfig) -> None:
        """Re-anchor gaze reference after a blink/wink without moving the OS cursor."""
        target_x = 0.5 + (gaze_x - self._neutral_x) * config.sensitivity
        target_y = 0.5 + (gaze_y - self._neutral_y) * config.sensitivity
        self._smooth_x = target_x
        self._smooth_y = target_y
        self._prev_norm_x = target_x
        self._prev_norm_y = target_y
        self._rem_x = 0.0
        self._rem_y = 0.0
        self.last_step = (0, 0)
        try:
            self._last_cursor_pos = pyautogui.position()
        except Exception:
            pass

    def recenter(self, gaze_x: float, gaze_y: float) -> None:
        """Set current gaze as neutral center and place cursor at screen center."""
        self._neutral_x = gaze_x
        self._neutral_y = gaze_y
        self._smooth_x = 0.5
        self._smooth_y = 0.5
        self._prev_norm_x = 0.5
        self._prev_norm_y = 0.5
        self._rem_x = 0.0
        self._rem_y = 0.0
        self.last_step = (0, 0)

        screen_w, screen_h = pyautogui.size()
        cx, cy = screen_w // 2, screen_h // 2
        pyautogui.moveTo(cx, cy)
        self._last_cursor_pos = (cx, cy)

    def map_gaze_to_normalized_screen(
        self,
        gaze_x: float,
        gaze_y: float,
        config: AppConfig,
    ) -> tuple[float, float]:
        """Apply sensitivity gain around neutral center, deadzone, and EMA smoothing."""
        dx = (gaze_x - self._neutral_x) * config.sensitivity
        dy = (gaze_y - self._neutral_y) * config.sensitivity

        # Keep unbounded in relative-delta mode so full-screen reach never saturates
        target_x = 0.5 + dx
        target_y = 0.5 + dy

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
        """Move cursor using relative gaze deltas so trackpad/mouse always stays usable."""
        norm_x, norm_y = self.map_gaze_to_normalized_screen(gaze_x, gaze_y, config)
        screen_w, screen_h = pyautogui.size()
        cur_x, cur_y = pyautogui.position()
        now = time.monotonic()

        # First frame: anchor without snapping the cursor away from where user left it
        if self._prev_norm_x is None or self._prev_norm_y is None:
            self._prev_norm_x = norm_x
            self._prev_norm_y = norm_y
            self._last_cursor_pos = (cur_x, cur_y)
            self.last_step = (0, 0)
            return cur_x, cur_y

        # Detect external trackpad/mouse movement and yield smoothly
        if self._last_cursor_pos is not None:
            ext_dx = abs(cur_x - self._last_cursor_pos[0])
            ext_dy = abs(cur_y - self._last_cursor_pos[1])
            if ext_dx > self._TRACKPAD_OVERRIDE_PX or ext_dy > self._TRACKPAD_OVERRIDE_PX:
                self._trackpad_yield_until = now + self._TRACKPAD_YIELD_SECONDS
                self._prev_norm_x = norm_x
                self._prev_norm_y = norm_y
                self._rem_x = 0.0
                self._rem_y = 0.0
                self._last_cursor_pos = (cur_x, cur_y)
                self.last_step = (0, 0)
                return cur_x, cur_y

        if now < self._trackpad_yield_until:
            self._prev_norm_x = norm_x
            self._prev_norm_y = norm_y
            self._last_cursor_pos = (cur_x, cur_y)
            self.last_step = (0, 0)
            return cur_x, cur_y

        delta_x = (norm_x - self._prev_norm_x) * (screen_w - 1) + self._rem_x
        delta_y = (norm_y - self._prev_norm_y) * (screen_h - 1) + self._rem_y
        self._prev_norm_x = norm_x
        self._prev_norm_y = norm_y

        step_x = int(delta_x)
        step_y = int(delta_y)
        self._rem_x = delta_x - step_x
        self._rem_y = delta_y - step_y

        if step_x == 0 and step_y == 0:
            self._last_cursor_pos = (cur_x, cur_y)
            self.last_step = (0, 0)
            return cur_x, cur_y

        px = max(2, min(screen_w - 3, cur_x + step_x))
        py = max(2, min(screen_h - 3, cur_y + step_y))
        pyautogui.moveTo(px, py)
        self._last_cursor_pos = (px, py)
        self.last_step = (step_x, step_y)
        return px, py

    def perform_click(self, button: str) -> None:
        """Perform a left or right mouse click at the current cursor position."""
        if button == "right":
            pyautogui.rightClick()
        else:
            pyautogui.leftClick()
