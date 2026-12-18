"""Windows platform adapter stub for future Windows port."""

from __future__ import annotations

import subprocess
from typing import Callable, Optional

from src.platform.base import PermissionStatus, PlatformAdapter

_WIN_HOTKEY_MAP = {
    "Cmd+Shift+Space": "<ctrl>+<shift>+<space>",
    "Esc": "<esc>",
    "Cmd+Shift+P": "<ctrl>+<shift>+p",
    "Ctrl+Shift+Space": "<ctrl>+<shift>+<space>",
}


class WindowsPlatformAdapter(PlatformAdapter):
    """Windows-ready adapter using pynput hotkeys and standard cursor control."""

    def __init__(self) -> None:
        self._hotkey_listener: Optional[object] = None

    def platform_name(self) -> str:
        return "Windows"

    def check_permissions(self) -> PermissionStatus:
        return PermissionStatus(
            camera_granted=None,
            accessibility_granted=True,
            camera_detail="Managed via Windows Privacy > Camera",
            accessibility_detail="Not required on Windows",
        )

    def open_camera_settings(self) -> None:
        subprocess.Popen(["cmd", "/c", "start", "ms-settings:privacy-webcam"], shell=False)

    def open_accessibility_settings(self) -> None:
        pass

    def register_hotkey(self, hotkey: str, callback: Callable[[], None]) -> None:
        self.unregister_hotkey()
        combo = _WIN_HOTKEY_MAP.get(hotkey, "<ctrl>+<shift>+<space>")
        try:
            from pynput import keyboard

            listener = keyboard.GlobalHotKeys({combo: callback})
            listener.daemon = True
            listener.start()
            self._hotkey_listener = listener
        except Exception:
            self._hotkey_listener = None

    def unregister_hotkey(self) -> None:
        if self._hotkey_listener is not None:
            try:
                self._hotkey_listener.stop()  # type: ignore[attr-defined]
            except Exception:
                pass
            self._hotkey_listener = None
