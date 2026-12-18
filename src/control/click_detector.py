"""State machine for Mode A (Left/Right Winks) and Mode B (Blink Timing)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

from src.config import AppConfig

ClickAction = Literal["left", "right"]
EyeState = Literal["open", "left_wink", "right_wink", "both_closed"]


@dataclass
class ClickDetectionResult:
    """Result of processing one frame of blink blendshape scores."""

    action: Optional[ClickAction] = None
    eye_state: EyeState = "open"


class ClickDetector:
    """Detects left/right clicks from eyeBlinkLeft and eyeBlinkRight blendshapes."""

    def __init__(self) -> None:
        self._last_click_ms: int = -10_000
        # Mode A (wink) state
        self._wink_candidate: Optional[Literal["left", "right"]] = None
        self._wink_start_ms: int = 0
        self._wink_fired_in_hold: bool = False
        self._simultaneous_blink_lock: bool = False

        # Mode B (blink timing) state
        self._both_closed_start_ms: Optional[int] = None
        self._last_short_blink_end_ms: Optional[int] = None

    def reset(self) -> None:
        """Reset all internal state (e.g., on mode switch or pause)."""
        self._wink_candidate = None
        self._wink_start_ms = 0
        self._wink_fired_in_hold = False
        self._simultaneous_blink_lock = False
        self._both_closed_start_ms = None
        self._last_short_blink_end_ms = None

    def update(
        self,
        left_blink: float,
        right_blink: float,
        timestamp_ms: int,
        config: AppConfig,
    ) -> ClickDetectionResult:
        """Process current eye blink scores and return eye state + optional click."""
        thresh = config.blink_threshold
        left_closed = left_blink >= thresh
        right_closed = right_blink >= thresh

        if left_closed and right_closed:
            eye_state: EyeState = "both_closed"
        elif left_closed:
            eye_state = "left_wink"
        elif right_closed:
            eye_state = "right_wink"
        else:
            eye_state = "open"

        if config.click_mode == "blink_timing":
            action = self._update_blink_timing(left_closed, right_closed, timestamp_ms, config)
        else:
            action = self._update_wink_mode(left_closed, right_closed, timestamp_ms, config)

        return ClickDetectionResult(action=action, eye_state=eye_state)

    def _in_cooldown(self, timestamp_ms: int, config: AppConfig) -> bool:
        return (timestamp_ms - self._last_click_ms) < config.click_cooldown_ms

    def _emit(self, action: ClickAction, timestamp_ms: int) -> ClickAction:
        self._last_click_ms = timestamp_ms
        return action

    def _update_wink_mode(
        self,
        left_closed: bool,
        right_closed: bool,
        timestamp_ms: int,
        config: AppConfig,
    ) -> Optional[ClickAction]:
        # Simultaneous blink -> ignore and lock until both eyes reopen
        if left_closed and right_closed:
            self._simultaneous_blink_lock = True
            self._wink_candidate = None
            self._wink_fired_in_hold = False
            return None

        # Both eyes open -> clear locks and candidate
        if not left_closed and not right_closed:
            self._simultaneous_blink_lock = False
            self._wink_candidate = None
            self._wink_fired_in_hold = False
            return None

        # If recovering from a normal simultaneous blink, ignore asymmetric tail
        if self._simultaneous_blink_lock:
            return None

        side: Literal["left", "right"] = "left" if left_closed else "right"
        if self._wink_candidate != side:
            self._wink_candidate = side
            self._wink_start_ms = timestamp_ms
            self._wink_fired_in_hold = False
            return None

        held_ms = timestamp_ms - self._wink_start_ms
        if not self._wink_fired_in_hold and held_ms >= config.wink_hold_min_ms:
            if self._in_cooldown(timestamp_ms, config):
                return None
            self._wink_fired_in_hold = True
            action: ClickAction = side
            if config.swap_winks:
                action = "right" if side == "left" else "left"
            return self._emit(action, timestamp_ms)

        return None

    def _update_blink_timing(
        self,
        left_closed: bool,
        right_closed: bool,
        timestamp_ms: int,
        config: AppConfig,
    ) -> Optional[ClickAction]:
        both_closed = left_closed and right_closed

        if both_closed:
            if self._both_closed_start_ms is None:
                self._both_closed_start_ms = timestamp_ms
            return None

        # Eyes just opened after being closed
        if self._both_closed_start_ms is not None:
            duration_ms = timestamp_ms - self._both_closed_start_ms
            self._both_closed_start_ms = None

            if self._in_cooldown(timestamp_ms, config):
                return None

            # Deliberate long blink -> Right Click
            if config.long_blink_min_ms <= duration_ms <= config.long_blink_max_ms:
                self._last_short_blink_end_ms = None
                return self._emit("right", timestamp_ms)

            # Quick blink -> check for double-blink (Left Click)
            if 35 <= duration_ms < config.long_blink_min_ms:
                if (
                    self._last_short_blink_end_ms is not None
                    and (timestamp_ms - self._last_short_blink_end_ms) <= config.double_blink_window_ms
                ):
                    self._last_short_blink_end_ms = None
                    return self._emit("left", timestamp_ms)

                self._last_short_blink_end_ms = timestamp_ms
                return None

        # Expire stale first-blink window
        if (
            self._last_short_blink_end_ms is not None
            and (timestamp_ms - self._last_short_blink_end_ms) > config.double_blink_window_ms
        ):
            self._last_short_blink_end_ms = None

        return None
