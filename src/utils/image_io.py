# src/utils/image_io.py
"""
Utilities for image input/output operations.
Handles saving QImages to buffers and other I/O tasks.
"""

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QImage


def save_image_to_buffer(image: QImage, fmt="PNG", quality: int = -1) -> bytes:
    """
    Save QImage to a memory buffer and return bytes.
    Accepts format as bytes/bytearray/memoryview or str for compatibility.
    """
    # normalize format
    if isinstance(fmt, (bytes, bytearray, memoryview)):
        try:
            fmt = fmt.decode()
        except (UnicodeDecodeError, AttributeError):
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
