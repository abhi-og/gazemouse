"""Tests for cursor mapping, smoothing, deadzone, and recentering."""

from src.config import AppConfig
from src.control.cursor import CursorController


def test_cursor_smoothing_and_recenter() -> None:
    ctrl = CursorController()
    cfg = AppConfig(sensitivity=2.0, smoothing=0.5, deadzone=0.005)

    # Initial point
    x0, y0 = ctrl.map_gaze_to_normalized_screen(0.5, 0.5, cfg)
    assert abs(x0 - 0.5) < 1e-6
    assert abs(y0 - 0.5) < 1e-6

    # Move right -> smoothed halfway from 0.5 to 0.7 = 0.6
    x1, y1 = ctrl.map_gaze_to_normalized_screen(0.6, 0.5, cfg)
    assert abs(x1 - 0.6) < 1e-6
    assert abs(y1 - 0.5) < 1e-6

    # Recenter at (0.6, 0.5) -> maps to (0.5, 0.5)
    ctrl.recenter(0.6, 0.5)
    x2, y2 = ctrl.map_gaze_to_normalized_screen(0.6, 0.5, cfg)
    assert abs(x2 - 0.5) < 1e-6
    assert abs(y2 - 0.5) < 1e-6
