"""Tests for cursor mapping, smoothing, full-screen reach, blink stabilization, and Notch HUD."""

from types import SimpleNamespace
from unittest.mock import patch

from src.config import AppConfig
from src.control.cursor import CursorController
from src.ui.notch_hud import _direction_label
from src.vision.tracker import GazeTracker


def test_cursor_smoothing_and_recenter() -> None:
    ctrl = CursorController()
    cfg = AppConfig(sensitivity=2.0, smoothing=0.5, deadzone=0.005)

    x0, y0 = ctrl.map_gaze_to_normalized_screen(0.5, 0.5, cfg)
    assert abs(x0 - 0.5) < 1e-6
    assert abs(y0 - 0.5) < 1e-6

    x1, y1 = ctrl.map_gaze_to_normalized_screen(0.6, 0.5, cfg)
    assert abs(x1 - 0.6) < 1e-6
    assert abs(y1 - 0.5) < 1e-6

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
        pos1 = ctrl.move_cursor(0.5, 0.5, cfg)
        assert pos1 == (500, 500)
        mock_move.assert_not_called()

        pos2 = ctrl.move_cursor(0.5, 0.5, cfg)
        assert pos2 == (700, 600)
        mock_move.assert_not_called()


def test_full_screen_reach_not_saturated() -> None:
    ctrl = CursorController()
    cfg = AppConfig(sensitivity=4.0, smoothing=0.85, deadzone=0.0)

    # Large positive gaze excursion should keep advancing beyond 0.98 in relative mode
    x_far, _ = ctrl.map_gaze_to_normalized_screen(0.8, 0.5, cfg)
    assert x_far > 1.0


def test_sync_anchor_prevents_post_blink_jump() -> None:
    ctrl = CursorController()
    cfg = AppConfig(sensitivity=2.5, smoothing=0.5, deadzone=0.0)

    with patch("src.control.cursor.pyautogui.size", return_value=(1000, 1000)), \
         patch("src.control.cursor.pyautogui.moveTo") as mock_move, \
         patch("src.control.cursor.pyautogui.position", return_value=(500, 500)):
        ctrl.move_cursor(0.5, 0.5, cfg)
        # Re-anchor after a blink shifted gaze slightly to (0.55, 0.58)
        ctrl.sync_anchor(0.55, 0.58, cfg)
        pos = ctrl.move_cursor(0.55, 0.58, cfg)
        assert pos == (500, 500)
        mock_move.assert_not_called()


def test_gaze_tracker_ignores_winking_eye_for_y_stability() -> None:
    # Build synthetic 478 landmarks where left eye is corrupted vertically during a wink
    landmarks = [SimpleNamespace(x=0.5, y=0.5) for _ in range(478)]
    # Right eye corners & iris (open, steady)
    landmarks[33] = SimpleNamespace(x=0.40, y=0.45)
    landmarks[133] = SimpleNamespace(x=0.46, y=0.45)
    landmarks[468] = SimpleNamespace(x=0.43, y=0.45)
    # Left eye corners & iris (corrupted downward during wink)
    landmarks[362] = SimpleNamespace(x=0.54, y=0.45)
    landmarks[263] = SimpleNamespace(x=0.60, y=0.45)
    landmarks[473] = SimpleNamespace(x=0.57, y=0.49)

    tracker = GazeTracker.__new__(GazeTracker)
    gx_open, gy_open = tracker._compute_gaze(landmarks, left_blink=0.05, right_blink=0.05)
    gx_wink, gy_wink = tracker._compute_gaze(landmarks, left_blink=0.85, right_blink=0.05)

    # When left eye winks, open right eye dictates dy=0 instead of being pulled down by 473
    assert gy_wink < gy_open


def test_notch_direction_labels() -> None:
    assert _direction_label(10.0, 0.0) == "RIGHT"
    assert _direction_label(-10.0, 0.0) == "LEFT"
    assert _direction_label(0.0, -10.0) == "UP"
    assert _direction_label(0.0, 10.0) == "DOWN"
    assert _direction_label(10.0, -10.0) == "UP-R"
