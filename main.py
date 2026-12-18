"""Application entry point for GazeMouse."""

from __future__ import annotations

import os
import sys

from PyQt6.QtWidgets import QApplication

from src.ui.main_window import MainWindow
from src.ui.theme import build_stylesheet


def main() -> int:
    # Avoid matplotlib cache permission warnings in restricted environments
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/gazemouse_mpl")
    # GazeMouse handles macOS Camera permissions on the main thread via AVFoundation;
    # prevent OpenCV from trying to spin the Cocoa run loop inside QThread.
    os.environ.setdefault("OPENCV_AVFOUNDATION_SKIP_AUTH", "1")

    app = QApplication(sys.argv)
    app.setApplicationName("GazeMouse")
    app.setStyleSheet(build_stylesheet())

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
