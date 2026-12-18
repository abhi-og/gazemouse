"""macOS platform implementation: TCC permissions, System Settings links, global hotkeys."""

from __future__ import annotations

import subprocess
from typing import Callable, Optional

from src.platform.base import PermissionStatus, PlatformAdapter

_HOTKEY_MAP = {
    "Cmd+Shift+Space": "<cmd>+<shift>+<space>",
    "Esc": "<esc>",
    "Cmd+Shift+P": "<cmd>+<shift>+p",
    "Ctrl+Shift+Space": "<ctrl>+<shift>+<space>",
}


class MacOSPlatformAdapter(PlatformAdapter):
    """macOS-specific permissions and global hotkey management."""

    def __init__(self) -> None:
        self._hotkey_listener: Optional[object] = None

    def platform_name(self) -> str:
        return "macOS"

    def check_permissions(self) -> PermissionStatus:
        cam_granted, cam_detail = self._check_camera_permission()
        ax_granted, ax_detail = self._check_accessibility_permission()
        return PermissionStatus(
            camera_granted=cam_granted,
            accessibility_granted=ax_granted,
            camera_detail=cam_detail,
            accessibility_detail=ax_detail,
        )

    def _check_camera_permission(self) -> tuple[Optional[bool], str]:
        try:
            import AVFoundation  # type: ignore

            status = AVFoundation.AVCaptureDevice.authorizationStatusForMediaType_(
                AVFoundation.AVMediaTypeVideo
            )
            # 0: NotDetermined, 1: Restricted, 2: Denied, 3: Authorized
            if status == 3:
                return True, "Granted"
            if status == 0:
                return False, "Not yet requested (will prompt when camera starts)"
            if status == 1:
                return False, "Restricted by system policy"
            return False, "Denied — enable in System Settings > Privacy & Security > Camera"
        except Exception:
            return None, "Unable to query automatically"

    def _check_accessibility_permission(self) -> tuple[Optional[bool], str]:
        try:
            import ApplicationServices  # type: ignore

            trusted = bool(ApplicationServices.AXIsProcessTrusted())
            if trusted:
                return True, "Granted"
            return False, "Required to move cursor & click — enable in Accessibility"
        except Exception:
            return None, "Unable to query automatically"

    def open_camera_settings(self) -> None:
        subprocess.Popen(
            ["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Camera"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def request_camera_permission(self, on_complete: Callable[[bool], None]) -> None:
        """Trigger macOS Camera authorization dialog safely from the main thread."""
        try:
            import AVFoundation  # type: ignore

            status = AVFoundation.AVCaptureDevice.authorizationStatusForMediaType_(
                AVFoundation.AVMediaTypeVideo
            )
            if status == 3:
                on_complete(True)
                return
            if status == 0:
                AVFoundation.AVCaptureDevice.requestAccessForMediaType_completionHandler_(
                    AVFoundation.AVMediaTypeVideo,
                    lambda granted: on_complete(bool(granted)),
                )
                return
            on_complete(False)
        except Exception:
            on_complete(True)

    def open_accessibility_settings(self) -> None:
        subprocess.Popen(
            ["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def register_hotkey(self, hotkey: str, callback: Callable[[], None]) -> None:
        self.unregister_hotkey()
        combo = _HOTKEY_MAP.get(hotkey, "<cmd>+<shift>+<space>")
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
