"""Configuration persistence and defaults for GazeMouse."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

ClickMode = Literal["wink", "blink_timing"]

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"

AVAILABLE_HOTKEYS = [
    "Cmd+Shift+Space",
    "Esc",
    "Cmd+Shift+P",
    "Ctrl+Shift+Space",
]


@dataclass
class AppConfig:
    """User-configurable settings persisted to config.json."""

    # Click mode: "wink" (Mode A) or "blink_timing" (Mode B)
    click_mode: str = "wink"
    swap_winks: bool = False

    # Cursor movement
    smoothing: float = 0.28  # 0.05 (very smooth) .. 0.85 (very responsive)
    sensitivity: float = 2.2  # 1.0 .. 5.0 gain
    deadzone: float = 0.003  # normalized movement threshold to suppress jitter

    # Blink & wink detection
    blink_threshold: float = 0.52  # 0.25 .. 0.85 blendshape score
    click_cooldown_ms: int = 550  # 200 .. 1500 ms
    double_blink_window_ms: int = 450  # Mode B: max gap between 2 quick blinks
    long_blink_min_ms: int = 500  # Mode B: min hold for deliberate long blink
    long_blink_max_ms: int = 1200  # Mode B: max hold before ignored as resting
    wink_hold_min_ms: int = 75  # Mode A: min asymmetric hold to avoid blink noise

    # Camera & Hotkey
    camera_index: int = 0
    mirror_camera: bool = True
    pause_hotkey: str = "Cmd+Shift+Space"

    # UI & Onboarding
    show_guide_on_startup: bool = True
    show_preview_on_startup: bool = False
    show_debug_overlay: bool = False
    show_notch_hud: bool = True

    def normalized(self) -> AppConfig:
        """Clamp numeric fields to safe ranges."""
        self.click_mode = self.click_mode if self.click_mode in ("wink", "blink_timing") else "wink"
        self.smoothing = max(0.05, min(0.85, float(self.smoothing)))
        self.sensitivity = max(1.0, min(5.0, float(self.sensitivity)))
        self.deadzone = max(0.0, min(0.05, float(self.deadzone)))
        self.blink_threshold = max(0.25, min(0.85, float(self.blink_threshold)))
        self.click_cooldown_ms = max(200, min(2000, int(self.click_cooldown_ms)))
        self.double_blink_window_ms = max(200, min(900, int(self.double_blink_window_ms)))
        self.long_blink_min_ms = max(350, min(1000, int(self.long_blink_min_ms)))
        self.long_blink_max_ms = max(self.long_blink_min_ms + 200, min(2500, int(self.long_blink_max_ms)))
        self.wink_hold_min_ms = max(30, min(300, int(self.wink_hold_min_ms)))
        self.camera_index = max(0, min(10, int(self.camera_index)))
        if self.pause_hotkey not in AVAILABLE_HOTKEYS:
            self.pause_hotkey = "Cmd+Shift+Space"
        return self


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> AppConfig:
    """Load configuration from JSON, falling back to defaults if missing or invalid."""
    if not path.exists():
        cfg = AppConfig()
        save_config(cfg, path)
        return cfg

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppConfig()
        valid_fields = {f for f in AppConfig.__dataclass_fields__}
        filtered = {k: v for k, v in raw.items() if k in valid_fields}
        return AppConfig(**filtered).normalized()
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return AppConfig()


def save_config(config: AppConfig, path: Path = DEFAULT_CONFIG_PATH) -> None:
    """Persist configuration to JSON."""
    config.normalized()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(config), indent=2) + "\n", encoding="utf-8")
