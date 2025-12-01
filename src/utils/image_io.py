# src/utils/image_io.py

"""
Utility module for image I/O operations.
Provides helper functions for saving QImage to memory buffers.
"""

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QImage


def save_image_to_buffer(image: QImage, fmt="PNG", quality: int = -1) -> bytes:
    """
    Save QImage to a memory buffer and return bytes.
    Accepts format as bytes/bytearray/memoryview or str for compatibility.

    Args:
        image: The QImage to save.
        fmt: Image format (default 'PNG'). Can be str, bytes, bytearray, or memoryview.
        quality: Image quality (-1 for default, 0-100 for JPEG/WebP).

    Returns:
        bytes: The image data as bytes.

    Raises:
        RuntimeError: If buffer cannot be opened or save fails.
    """
    # normalize format
    if isinstance(fmt, (bytes, bytearray, memoryview)):
        try:
            fmt = fmt.decode()
        except Exception:
            fmt = str(fmt)

    if fmt is None:
        fmt = "PNG"

    buf = QBuffer()
    opened = buf.open(QIODevice.WriteOnly)
    if not opened:
        raise RuntimeError("Failed to open QBuffer for writing")

    try:
        ok = image.save(buf, fmt, quality)
        if not ok:
            raise RuntimeError(f"QImage.save returned False for format={fmt}")
        buf.seek(0)
        return bytes(buf.data())
    finally:
        buf.close()
