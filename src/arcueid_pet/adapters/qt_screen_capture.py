from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from PySide6.QtGui import QGuiApplication, QImage

from arcueid_pet.core.ports import ScreenCapturePort


def grab_screen_by_index(screen_index: int) -> QImage:
    screens = QGuiApplication.screens()
    if not screens:
        return QImage()
    idx = min(max(0, screen_index), len(screens) - 1)
    screen = screens[idx]
    pix = screen.grabWindow(0)
    return pix.toImage()


def grab_full_screen_primary() -> QImage:
    return grab_screen_by_index(0)


class QtPrimaryScreenCapture(ScreenCapturePort):
    def __init__(
        self,
        capture_mode: Literal["full_screen", "foreground_window"],
        status_callback: Callable[[str], None] | None = None,
        *,
        screen_index: int = 0,
    ) -> None:
        self._capture_mode = capture_mode
        self._status_callback = status_callback
        self._warned = False
        self._screen_index = screen_index

    def capture_primary_screen_image(self) -> QImage:
        if self._capture_mode == "foreground_window" and not self._warned:
            self._warned = True
            if self._status_callback is not None:
                self._status_callback(
                    "foreground_window capture not implemented; using full screen"
                )
        return grab_screen_by_index(self._screen_index)
