# tests/unit/test_image_reader.py

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from src.image_reader import ImageReaderTab


# Anchor: image-reader-fixture
@pytest.fixture
def image_reader_tab(qtbot):
    tab = ImageReaderTab()
    qtbot.addWidget(tab)
    return tab


# Anchor: image-reader-initial-state
def test_initial_state(image_reader_tab):
    """Test the initial state of the UI components."""
    assert image_reader_tab.lbl_preview.text() == "No image loaded"
    assert image_reader_tab.txt_result.toPlainText() == ""
    assert not image_reader_tab.btn_copy.isEnabled()


# Anchor: image-reader-open-success
@patch("src.image_reader.QFileDialog.getOpenFileName")
@patch("src.workers.cv2.imread")
@patch("src.image_reader.cv2.cvtColor")
@patch("src.workers.cv2.QRCodeDetector")
def test_open_file_success(
    mock_detector_cls,
    mock_cvtColor,
    mock_imread,
    mock_get_open_file_name,
    image_reader_tab,
    qtbot,
):
    """Test opening a file and successfully detecting a QR code."""
    # Mock file selection
    mock_get_open_file_name.return_value = ("/path/to/image.png", "Images (*.png)")

    # Mock image loading with proper numpy array
    mock_img = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_imread.return_value = mock_img

    # Mock color conversion (return a dummy array with shape)
    mock_rgb_img = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_cvtColor.return_value = mock_rgb_img

    # Mock QR detection
    mock_detector = mock_detector_cls.return_value
    mock_detector.detectAndDecode.return_value = ("Detected QR Data", None, None)

    # Trigger action
    image_reader_tab.open_file()

    # Wait for the threadpool to finish processing
    image_reader_tab.threadpool.waitForDone(5000)

    # Process events to ensure signals are delivered
    from PySide6.QtCore import QCoreApplication

    QCoreApplication.processEvents()
    qtbot.wait(50)

    # Assertions
    mock_get_open_file_name.assert_called_once()
    mock_imread.assert_called_with("/path/to/image.png")

    assert image_reader_tab.txt_result.toPlainText() == "Detected QR Data"
    assert image_reader_tab.btn_copy.isEnabled()
    assert image_reader_tab.lbl_preview.pixmap() is not None


# Anchor: image-reader-open-no-qr
@patch("src.image_reader.QFileDialog.getOpenFileName")
@patch("src.workers.cv2.imread")
@patch("src.image_reader.cv2.cvtColor")
@patch("src.workers.cv2.QRCodeDetector")
def test_open_file_no_qr(
    mock_detector_cls,
    mock_cvtColor,
    mock_imread,
    mock_get_open_file_name,
    image_reader_tab,
    qtbot,
):
    """Test opening a file with no QR code."""
    # Mock file selection
    mock_get_open_file_name.return_value = ("/path/to/image.png", "Images (*.png)")

    # Mock image loading with proper numpy array
    mock_img = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_imread.return_value = mock_img

    # Mock color conversion
    mock_rgb_img = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_cvtColor.return_value = mock_rgb_img

    # Mock QR detection (Empty string means no data)
    mock_detector = mock_detector_cls.return_value
    mock_detector.detectAndDecode.return_value = ("", None, None)

    # Trigger action
    image_reader_tab.open_file()

    # Wait for the threadpool to finish processing
    image_reader_tab.threadpool.waitForDone(5000)

    # Process events to ensure signals are delivered
    from PySide6.QtCore import QCoreApplication

    QCoreApplication.processEvents()
    qtbot.wait(50)

    # Assertions
    assert image_reader_tab.txt_result.toPlainText() == "No QR code detected."
    assert not image_reader_tab.btn_copy.isEnabled()


# Anchor: image-reader-open-error
@patch("src.image_reader.QFileDialog.getOpenFileName")
@patch("src.workers.cv2.imread")
@patch("src.image_reader.QMessageBox.critical")
def test_open_file_load_error(
    mock_critical, mock_imread, mock_get_open_file_name, image_reader_tab, qtbot
):
    """Test error handling when image fails to load."""
    # Mock file selection
    mock_get_open_file_name.return_value = ("/path/to/bad_image.png", "Images (*.png)")

    # Mock image loading failure
    mock_imread.return_value = None

    # Trigger action
    image_reader_tab.open_file()

    # Wait for the threadpool to finish processing
    image_reader_tab.threadpool.waitForDone(5000)

    # Process events to ensure signals are delivered
    from PySide6.QtCore import QCoreApplication

    QCoreApplication.processEvents()
    qtbot.wait(50)

    # Assertions
    mock_critical.assert_called_once()
    assert image_reader_tab.lbl_preview.text() == "Failed to load image"


# Anchor: image-reader-clipboard
@patch("src.image_reader.QGuiApplication.clipboard")
def test_copy_to_clipboard(mock_clipboard, image_reader_tab):
    """Test copying result to clipboard."""
    image_reader_tab.txt_result.setText("Test Data")
    image_reader_tab.btn_copy.setEnabled(True)

    mock_clip_instance = MagicMock()
    mock_clipboard.return_value = mock_clip_instance

    image_reader_tab.copy_to_clipboard()

    mock_clip_instance.setText.assert_called_with("Test Data")
