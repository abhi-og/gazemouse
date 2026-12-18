"""Tests for Mode A (Winks) and Mode B (Blink Timing) click detection."""

from src.config import AppConfig
from src.control.click_detector import ClickDetector


def test_mode_a_left_and_right_winks() -> None:
    det = ClickDetector()
    cfg = AppConfig(click_mode="wink", blink_threshold=0.5, wink_hold_min_ms=60, click_cooldown_ms=300)

    # Left wink held >= 60ms -> left click
    assert det.update(0.8, 0.1, 1000, cfg).action is None
    res = det.update(0.8, 0.1, 1080, cfg)
    assert res.action == "left"
    assert res.eye_state == "left_wink"

    # Holding longer should not fire again
    assert det.update(0.8, 0.1, 1200, cfg).action is None

    # Open eyes, then right wink after cooldown
    assert det.update(0.1, 0.1, 1300, cfg).action is None
    assert det.update(0.1, 0.8, 1450, cfg).action is None
    res = det.update(0.1, 0.8, 1520, cfg)
    assert res.action == "right"
    assert res.eye_state == "right_wink"


def test_mode_a_simultaneous_blink_ignored_even_with_asymmetric_release() -> None:
    det = ClickDetector()
    cfg = AppConfig(click_mode="wink", blink_threshold=0.5, wink_hold_min_ms=50)

    # Both eyes close -> ignored and locked
    res = det.update(0.8, 0.8, 1000, cfg)
    assert res.action is None
    assert res.eye_state == "both_closed"

    # One eye opens slightly before the other -> still ignored
    assert det.update(0.8, 0.1, 1060, cfg).action is None
    assert det.update(0.8, 0.1, 1140, cfg).action is None

    # Both open -> lock clears
    assert det.update(0.1, 0.1, 1200, cfg).eye_state == "open"


def test_mode_a_swap_winks() -> None:
    det = ClickDetector()
    cfg = AppConfig(click_mode="wink", swap_winks=True, wink_hold_min_ms=50)

    det.update(0.8, 0.1, 1000, cfg)
    assert det.update(0.8, 0.1, 1060, cfg).action == "right"


def test_mode_b_double_blink_and_long_blink() -> None:
    det = ClickDetector()
    cfg = AppConfig(
        click_mode="blink_timing",
        blink_threshold=0.5,
        double_blink_window_ms=450,
        long_blink_min_ms=500,
        long_blink_max_ms=1200,
        click_cooldown_ms=300,
    )

    # First quick blink (100ms) -> ignored
    det.update(0.8, 0.8, 1000, cfg)
    assert det.update(0.1, 0.1, 1100, cfg).action is None

    # Second quick blink within window -> left click
    det.update(0.8, 0.8, 1250, cfg)
    assert det.update(0.1, 0.1, 1340, cfg).action == "left"

    # Deliberate long blink (650ms) after cooldown -> right click
    det.update(0.8, 0.8, 2000, cfg)
    assert det.update(0.1, 0.1, 2650, cfg).action == "right"


def test_mode_b_single_blink_ignored() -> None:
    det = ClickDetector()
    cfg = AppConfig(click_mode="blink_timing", double_blink_window_ms=400)

    det.update(0.8, 0.8, 1000, cfg)
    assert det.update(0.1, 0.1, 1120, cfg).action is None
    # Wait past double-blink window
    assert det.update(0.1, 0.1, 1700, cfg).action is None
