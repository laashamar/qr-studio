# tests/unit/test_generator_extra.py

"""
Additional unit tests for the GeneratorTab, focusing on image scaling and format handling.
"""

from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from src.generator import GeneratorTab
from src.utils.image_io import save_image_to_buffer


@pytest.fixture
def generator(qtbot):
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    return widget


def test_handle_generation_result_scales_large_image(generator):
    """Test that handle_generation_result properly handles large images and can be saved to PNG."""
    # Create a large image (larger than the preview label's minimum size of 300x300)
    large_image = QImage(600, 600, QImage.Format_ARGB32)
    large_image.fill(Qt.blue)

    # Use the helper to save the image to PNG bytes
    png_data = save_image_to_buffer(large_image, 'PNG')

    # Assert the result is a PNG by header
    assert png_data.startswith(b'\x89PNG'), "Image data should start with PNG header"

    # Create mock QR and use the actual PNG data
    mock_qr = MagicMock()

    # Call the handler
    generator.handle_generation_result((png_data, mock_qr))

    # Verify the handler processed it correctly
    assert generator.current_qr == mock_qr
    assert generator.btn_save.isEnabled() is True
    assert not generator.lbl_preview.pixmap().isNull()

    # Verify scaling happened (pixmap should fit within label size)
    pixmap = generator.lbl_preview.pixmap()
    assert pixmap.width() <= generator.lbl_preview.width()
    assert pixmap.height() <= generator.lbl_preview.height()
