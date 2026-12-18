"""Platform factory returning the appropriate OS adapter."""

from __future__ import annotations

import sys

from src.platform.base import PermissionStatus, PlatformAdapter


def get_platform_adapter() -> PlatformAdapter:
    """Instantiate the PlatformAdapter for the current operating system."""
    if sys.platform == "darwin":
        from src.platform.macos import MacOSPlatformAdapter

        return MacOSPlatformAdapter()
    if sys.platform.startswith("win"):
        from src.platform.windows import WindowsPlatformAdapter

        return WindowsPlatformAdapter()

    # Fallback to Windows-style generic pynput adapter on Linux/other
    from src.platform.windows import WindowsPlatformAdapter

    return WindowsPlatformAdapter()


__all__ = ["PermissionStatus", "PlatformAdapter", "get_platform_adapter"]
