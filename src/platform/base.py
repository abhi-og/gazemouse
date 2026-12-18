"""Abstract platform interface for OS-specific permissions and global hotkeys."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class PermissionStatus:
    """Represents OS permission states for camera and accessibility/input control."""

    camera_granted: Optional[bool]
    accessibility_granted: Optional[bool]
    camera_detail: str
    accessibility_detail: str


class PlatformAdapter(ABC):
    """OS-specific operations isolated from core tracking and UI logic."""

    @abstractmethod
    def platform_name(self) -> str:
        """Human-readable OS name."""

    @abstractmethod
    def check_permissions(self) -> PermissionStatus:
        """Query current Camera and Accessibility/input control permissions."""

    def request_camera_permission(self, on_complete: Callable[[bool], None]) -> None:
        """Request OS camera permission on the main thread when needed."""
        on_complete(True)

    @abstractmethod
    def open_camera_settings(self) -> None:
        """Open OS privacy settings for Camera."""

    @abstractmethod
    def open_accessibility_settings(self) -> None:
        """Open OS privacy settings for Accessibility / input control."""

    @abstractmethod
    def register_hotkey(self, hotkey: str, callback: Callable[[], None]) -> None:
        """Register a global pause/resume hotkey."""

    @abstractmethod
    def unregister_hotkey(self) -> None:
        """Unregister any active global hotkey."""
