# tests/unit/test_image_reader.py

"""
Unit tests for the ImageReaderTab UI.
"""

from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from src.image_reader import ImageReaderTab


@pytest.fixture
def image_reader(qtbot):
    """Fixture for ImageReaderTab with proper cleanup."""
    widget = ImageReaderTab()
    qtbot.addWidget(widget)
    yield widget
    # Ensure threadpool is cleaned up
    widget.threadpool.waitForDone(1000)
    widget.threadpool.clear()


def test_initial_state(image_reader):
    """Test the initial state of the ImageReaderTab widget."""
    widget = image_reader

    assert widget.lbl_preview.text() == "No image loaded"
    assert widget.txt_result.toPlainText() == ""
    assert widget.btn_open.isEnabled() is True
    assert widget.btn_copy.isEnabled() is False


def test_open_file_and_process(qtbot, image_reader):
    """Test the complete file opening and processing workflow with mocks."""
    widget = image_reader

    # Mock the QFileDialog to return a fake file path
    with patch(
        "PySide6.QtWidgets.QFileDialog.getOpenFileName",
        return_value=("fake/path/image.png", ""),
    ):
        # Mock the worker to avoid real image processing
        with patch("src.image_reader.ImageProcessingWorker") as MockWorker:
            # Configure the mock instance that will be created
            mock_instance = MockWorker.return_value
            mock_instance.signals.result = MagicMock()
            mock_instance.signals.error = MagicMock()
            mock_instance.signals.finished = MagicMock()

            # Mock the threadpool to check that the worker is started
            with patch.object(widget.threadpool, "start") as mock_start:
                # Simulate user clicking the "Open File" button
                qtbot.mouseClick(widget.btn_open, Qt.MouseButton.LeftButton)

                # Verify UI state during processing
                assert widget.lbl_preview.text() == "Loading image..."
                assert widget.btn_open.isEnabled() is False

                # Verify the worker was created and started correctly
                MockWorker.assert_called_with("fake/path/image.png")
                mock_start.assert_called_with(mock_instance)

                # --- Simulate Success ---
                # Create a fake successful result from the worker
                mock_image = QImage(10, 10, QImage.Format.Format_RGB32)
                success_result = {
                    "image": mock_image,
                    "qr_data": "https://example.com",
                    "error": None,
                }
                # Emit the mocked result signal
                mock_instance.signals.result.connect.call_args[0][0](success_result)

                # Verify UI updates after success
                assert widget.lbl_preview.pixmap() is not None
                assert widget.txt_result.toPlainText() == "https://example.com"
                assert widget.btn_copy.isEnabled() is True

                # --- Simulate Finished ---
                # Emit the finished signal
                mock_instance.signals.finished.connect.call_args[0][0]()
                assert widget.btn_open.isEnabled() is True


def test_handle_processing_error(image_reader):
    """Test how the UI handles a processing error from the worker."""
    widget = image_reader

    # Mock the QMessageBox to prevent it from blocking the test
    with patch("PySide6.QtWidgets.QMessageBox.critical") as mock_msg_box:
        # Simulate an error signal from the worker
        error_tuple = (RuntimeError, "File is corrupted", "Traceback...")
        widget.handle_processing_error(error_tuple)

        # Verify UI state after error
        assert widget.lbl_preview.text() == "Error loading image"
        assert widget.btn_copy.isEnabled() is False
        mock_msg_box.assert_called_once_with(
            widget, "Error", "Processing failed: File is corrupted"
        )


def test_copy_to_clipboard(image_reader):
    """Test the 'Copy to Clipboard' functionality."""
    widget = image_reader

    # Set some text in the result box
    test_text = "QR-DATA"
    widget.txt_result.setText(test_text)

    # Mock the clipboard
    mock_clipboard = MagicMock()
    with patch("PySide6.QtGui.QGuiApplication.clipboard", return_value=mock_clipboard):
        widget.copy_to_clipboard()
        mock_clipboard.setText.assert_called_once_with(test_text)
