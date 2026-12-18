"""Tests for cursor mapping, smoothing, trackpad coexistence, and recentering."""

from unittest.mock import patch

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
    with patch("src.control.cursor.pyautogui.size", return_value=(1000, 800)), \
         patch("src.control.cursor.pyautogui.moveTo") as mock_move:
        ctrl.recenter(0.6, 0.5)
        mock_move.assert_called_once_with(500, 400)
    x2, y2 = ctrl.map_gaze_to_normalized_screen(0.6, 0.5, cfg)
    assert abs(x2 - 0.5) < 1e-6
    assert abs(y2 - 0.5) < 1e-6


def test_trackpad_override_does_not_snap_back() -> None:
    ctrl = CursorController()
    cfg = AppConfig(sensitivity=2.0, smoothing=0.5, deadzone=0.001)

    with patch("src.control.cursor.pyautogui.size", return_value=(1000, 1000)), \
         patch("src.control.cursor.pyautogui.moveTo") as mock_move, \
         patch("src.control.cursor.pyautogui.position", side_effect=[(500, 500), (700, 600), (700, 600)]):
        # Frame 1: anchors to current cursor (500, 500) without moving
        pos1 = ctrl.move_cursor(0.5, 0.5, cfg)
        assert pos1 == (500, 500)
        mock_move.assert_not_called()

        # Frame 2: user moved trackpad to (700, 600) -> yields & keeps (700, 600)
        pos2 = ctrl.move_cursor(0.5, 0.5, cfg)
        assert pos2 == (700, 600)
        mock_move.assert_not_called()
