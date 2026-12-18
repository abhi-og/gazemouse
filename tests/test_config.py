"""Tests for configuration loading, saving, and clamping."""

from pathlib import Path

from src.config import AppConfig, load_config, save_config


def test_load_creates_default_if_missing(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg = load_config(cfg_path)
    assert cfg.click_mode == "wink"
    assert cfg.show_guide_on_startup is True
    assert cfg_path.exists()


def test_save_and_reload_roundtrip(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg = AppConfig(
        click_mode="blink_timing",
        swap_winks=True,
        smoothing=0.4,
        camera_index=1,
        show_guide_on_startup=False,
    )
    save_config(cfg, cfg_path)
    loaded = load_config(cfg_path)
    assert loaded.click_mode == "blink_timing"
    assert loaded.swap_winks is True
    assert loaded.smoothing == 0.4
    assert loaded.camera_index == 1
    assert loaded.show_guide_on_startup is False


def test_corrupt_json_falls_back_to_defaults(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text("{not valid json", encoding="utf-8")
    loaded = load_config(cfg_path)
    assert loaded == AppConfig()


def test_clamping_out_of_range_values() -> None:
    cfg = AppConfig(smoothing=5.0, blink_threshold=-1.0, click_cooldown_ms=10).normalized()
    assert cfg.smoothing == 0.85
    assert cfg.blink_threshold == 0.25
    assert cfg.click_cooldown_ms == 200
