from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from PySide6.QtGui import QGuiApplication, QImage

from arcueid_pet.core.ports import ScreenCapturePort


def grab_full_screen_primary() -> QImage:
    screen = QGuiApplication.primaryScreen()
    if screen is None:
        return QImage()
    pix = screen.grabWindow(0)
    return pix.toImage()


class QtPrimaryScreenCapture(ScreenCapturePort):
    def __init__(
        self,
        capture_mode: Literal["full_screen", "foreground_window"],
        status_callback: Callable[[str], None] | None = None,
    ) -> None:
        self._capture_mode = capture_mode
        self._status_callback = status_callback
        self._warned = False

    def capture_primary_screen_image(self) -> QImage:
        if self._capture_mode == "foreground_window" and not self._warned:
            self._warned = True
            if self._status_callback is not None:
                self._status_callback(
                    "foreground_window capture not implemented; using full screen"
                )
        return grab_full_screen_primary()
