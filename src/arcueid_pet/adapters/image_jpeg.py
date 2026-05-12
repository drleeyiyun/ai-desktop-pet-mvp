from __future__ import annotations

from PySide6.QtCore import QByteArray, QBuffer, Qt
from PySide6.QtGui import QImage


def qimage_to_jpeg_scaled(image: QImage, *, max_edge_px: int, quality: int) -> bytes:
    w, h = image.width(), image.height()
    if w <= 0 or h <= 0:
        return b""
    longest = max(w, h)
    if longest > max_edge_px:
        scale = max_edge_px / float(longest)
        image = image.scaled(
            int(w * scale),
            int(h * scale),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QBuffer.OpenModeFlag.WriteOnly)
    image.save(buf, "JPEG", quality)
    return bytes(ba)
