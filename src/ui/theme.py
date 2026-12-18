"""Minimalist macOS-native light/dark theme and QSS stylesheet."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication


def is_dark_mode() -> bool:
    """Detect current OS dark/light appearance."""
    hints = QGuiApplication.styleHints()
    if hasattr(hints, "colorScheme"):
        return hints.colorScheme() == Qt.ColorScheme.Dark
    return False


def get_palette() -> dict[str, str]:
    """Return soft neutral palette tokens matching macOS appearance."""
    if is_dark_mode():
        return {
            "bg": "#161618",
            "surface": "#202024",
            "surface_alt": "#28282D",
            "border": "#323238",
            "text": "#F4F4F5",
            "text_muted": "#A1A1AA",
            "accent": "#0A84FF",
            "accent_hover": "#3399FF",
            "green": "#30D158",
            "green_bg": "rgba(48, 209, 88, 0.14)",
            "amber": "#FF9F0A",
            "amber_bg": "rgba(255, 159, 10, 0.14)",
            "red": "#FF453A",
            "red_bg": "rgba(255, 69, 58, 0.14)",
            "pill_bg": "#2A2A30",
        }
    return {
        "bg": "#F5F5F7",
        "surface": "#FFFFFF",
        "surface_alt": "#F0F0F4",
        "border": "#E2E2E8",
        "text": "#1D1D1F",
        "text_muted": "#6E6E73",
        "accent": "#007AFF",
        "accent_hover": "#0062CC",
        "green": "#248A3D",
        "green_bg": "rgba(40, 205, 65, 0.14)",
        "amber": "#B25000",
        "amber_bg": "rgba(255, 149, 0, 0.15)",
        "red": "#D70015",
        "red_bg": "rgba(255, 59, 48, 0.13)",
        "pill_bg": "#EAEAEE",
    }


def build_stylesheet() -> str:
    """Build clean QSS for all GazeMouse windows and dialogs."""
    p = get_palette()
    return f"""
    QWidget {{
        background-color: {p['bg']};
        color: {p['text']};
        font-family: -apple-system, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
        font-size: 13px;
    }}
    QFrame#Card {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: 14px;
    }}
    QFrame#SubCard {{
        background-color: {p['surface_alt']};
        border: 1px solid {p['border']};
        border-radius: 10px;
    }}
    QLabel#Title {{
        font-size: 17px;
        font-weight: 600;
        background: transparent;
    }}
    QLabel#SectionTitle {{
        font-size: 13px;
        font-weight: 600;
        background: transparent;
    }}
    QLabel#Muted {{
        color: {p['text_muted']};
        font-size: 12px;
        background: transparent;
    }}
    QLabel#ModeBadge {{
        background-color: {p['pill_bg']};
        color: {p['text']};
        border-radius: 10px;
        padding: 4px 10px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton {{
        background-color: {p['surface']};
        color: {p['text']};
        border: 1px solid {p['border']};
        border-radius: 9px;
        padding: 7px 14px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background-color: {p['surface_alt']};
    }}
    QPushButton#PrimaryButton {{
        background-color: {p['accent']};
        color: #FFFFFF;
        border: none;
        border-radius: 11px;
        padding: 10px 20px;
        font-size: 14px;
        font-weight: 600;
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {p['accent_hover']};
    }}
    QPushButton#IconButton {{
        background-color: transparent;
        border: 1px solid {p['border']};
        border-radius: 8px;
        padding: 5px 9px;
        font-size: 12px;
    }}
    QPushButton#IconButton:hover {{
        background-color: {p['surface_alt']};
    }}
    QPushButton#IconButton:checked {{
        background-color: {p['accent']};
        color: #FFFFFF;
        border-color: {p['accent']};
    }}
    QPushButton#LinkButton {{
        background: transparent;
        border: none;
        color: {p['accent']};
        padding: 2px 4px;
        font-size: 12px;
    }}
    QPushButton#LinkButton:hover {{
        text-decoration: underline;
    }}
    QComboBox {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: 8px;
        padding: 5px 10px;
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: {p['border']};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {p['accent']};
        width: 16px;
        height: 16px;
        margin: -6px 0;
        border-radius: 8px;
    }}
    QCheckBox, QRadioButton {{
        background: transparent;
        spacing: 8px;
    }}
    QProgressBar {{
        background-color: {p['pill_bg']};
        border: none;
        border-radius: 4px;
        height: 7px;
        text-align: center;
    }}
    QProgressBar::chunk {{
        background-color: {p['accent']};
        border-radius: 4px;
    }}
    """
