# tests/unit/test_generator_extra.py

"""
Additional tests for generator functionality.
Tests the image save helper and related QImage operations.
"""

import pytest
from PySide6.QtGui import QColor, QImage

from src.utils.image_io import save_image_to_buffer


def test_save_image_to_buffer_png():
    """Test saving a QImage to PNG format in memory."""
    # Create a simple 10x10 red image
    image = QImage(10, 10, QImage.Format_ARGB32)
    image.fill(QColor(255, 0, 0, 255))

    data = save_image_to_buffer(image, "PNG")

    # Check PNG magic header
    assert data.startswith(b"\x89PNG")
    assert len(data) > 0


def test_save_image_to_buffer_bytes_format():
    """Test that format as bytes/bytearray is normalized correctly."""
    image = QImage(5, 5, QImage.Format_ARGB32)
    image.fill(QColor(0, 255, 0, 255))

    # Pass format as bytes
    data = save_image_to_buffer(image, b"PNG")
    assert data.startswith(b"\x89PNG")

    # Pass format as bytearray
    data2 = save_image_to_buffer(image, bytearray(b"PNG"))
    assert data2.startswith(b"\x89PNG")


def test_save_image_to_buffer_none_format():
    """Test that None format defaults to PNG."""
    image = QImage(5, 5, QImage.Format_ARGB32)
    image.fill(QColor(0, 0, 255, 255))

    data = save_image_to_buffer(image, None)
    assert data.startswith(b"\x89PNG")


def test_save_image_to_buffer_invalid_format():
    """Test that invalid format raises RuntimeError."""
    image = QImage(5, 5, QImage.Format_ARGB32)
    image.fill(QColor(128, 128, 128, 255))

    with pytest.raises(RuntimeError, match="QImage.save returned False"):
        save_image_to_buffer(image, "INVALID_FORMAT_XYZ")


def test_handle_generation_result_scales_large_image(qtbot):
    """
    Test that handle_generation_result properly scales a large QR image.
    Uses the save_image_to_buffer helper to verify PNG output.
    """
    from unittest.mock import MagicMock

    from src.generator import GeneratorTab

    # Create widget
    widget = GeneratorTab()
    qtbot.addWidget(widget)

    # Create a mock QR object and large PNG data
    mock_qr = MagicMock()

    # Create a 500x500 image (larger than preview label)
    large_image = QImage(500, 500, QImage.Format_ARGB32)
    large_image.fill(QColor(0, 0, 0, 255))

    # Get the PNG data using our helper
    png_data = save_image_to_buffer(large_image, "PNG")

    # Verify PNG header
    assert png_data.startswith(b"\x89PNG")

    # Call handle_generation_result
    widget.handle_generation_result((png_data, mock_qr))

    # Verify the QR object was stored
    assert widget.current_qr == mock_qr

    # Verify save button is enabled
    assert widget.btn_save.isEnabled() is True

    # Verify pixmap was set and not null
    assert not widget.lbl_preview.pixmap().isNull()

    # Verify the pixmap was scaled down (should fit in preview label)
    pixmap = widget.lbl_preview.pixmap()
    assert pixmap.width() <= widget.lbl_preview.width()
    assert pixmap.height() <= widget.lbl_preview.height()
