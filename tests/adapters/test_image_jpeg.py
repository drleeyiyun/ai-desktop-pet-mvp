from PySide6.QtGui import QImage

from arcueid_pet.adapters.image_jpeg import qimage_to_jpeg_scaled


def test_scale_and_jpeg_roundtrip_smaller() -> None:
    img = QImage(800, 600, QImage.Format.Format_RGB32)
    img.fill(0x00FF00)
    jpeg = qimage_to_jpeg_scaled(img, max_edge_px=400, quality=75)
    assert jpeg.startswith(b"\xff\xd8")
    assert len(jpeg) < 800 * 600 * 4
