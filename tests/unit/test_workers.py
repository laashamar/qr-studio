# tests/unit/test_workers_image.py

"""
Supplemental unit tests for src/workers.py to close coverage gaps.
Focuses on ImageProcessingWorker, CameraDiagnosticWorker, and QRSaverWorker.
"""

from unittest.mock import MagicMock, Mock, patch

import cv2
import numpy as np

from src.workers import (
    CameraDiagnosticWorker,
    ImageProcessingWorker,
    QRSaverWorker,
)

# --- QRSaverWorker Tests ---


@patch("src.workers.sys.modules", {})
def test_qr_saver_worker_png_success(qtbot):
    """Test saving QR code as PNG (default format)."""
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.png"
    scale = 10
    border = 4

    worker = QRSaverWorker(mock_qr, file_path, scale, border)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert
    assert blocker.args[0] == file_path
    mock_qr.save.assert_called_once()
    assert mock_qr.save.call_args[0][0] == file_path


@patch("src.workers.sys.modules")
def test_qr_saver_worker_svg_with_premium_handler(mock_modules, qtbot):
    """Test SVG save with premium handler available."""
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.svg"
    scale = 10
    border = 4

    # Mock premium_io module
    mock_premium_io = Mock()
    mock_handler = Mock()
    mock_premium_io.get_format_handler.return_value = mock_handler
    mock_modules.__contains__ = lambda self, key: key == ".premium.premium_io"
    mock_modules.__getitem__ = lambda self, key: (
        mock_premium_io if key == ".premium.premium_io" else None
    )

    worker = QRSaverWorker(mock_qr, file_path, scale, border)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert
    assert blocker.args[0] == file_path
    mock_premium_io.get_format_handler.assert_called_once_with("svg")
    mock_handler.assert_called_once_with(mock_qr, file_path, scale, border)
    # QR object's save should NOT be called when premium handler is used
    mock_qr.save.assert_not_called()


@patch("src.workers.sys.modules", {})
def test_qr_saver_worker_svg_without_premium(qtbot):
    """Test SVG save falls back to default when premium not available."""
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.svg"
    scale = 10
    border = 4

    worker = QRSaverWorker(mock_qr, file_path, scale, border)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert
    assert blocker.args[0] == file_path
    # Should fall back to default save
    mock_qr.save.assert_called_once()


@patch("src.workers.sys.modules")
def test_qr_saver_worker_svg_handler_import_error(mock_modules, qtbot):
    """Test SVG save handles ImportError gracefully."""
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.svg"

    # Mock premium_io but make get_format_handler raise ImportError
    mock_premium_io = Mock()
    mock_premium_io.get_format_handler.side_effect = ImportError("Module not found")
    mock_modules.__contains__ = lambda self, key: key == ".premium.premium_io"
    mock_modules.__getitem__ = lambda self, key: (
        mock_premium_io if key == ".premium.premium_io" else None
    )

    worker = QRSaverWorker(mock_qr, file_path, 10, 4)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert - Should fall back to default save
    assert blocker.args[0] == file_path
    mock_qr.save.assert_called_once()


@patch("src.workers.sys.modules")
def test_qr_saver_worker_svg_handler_attribute_error(mock_modules, qtbot):
    """Test SVG save handles AttributeError gracefully."""
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.svg"

    # Mock premium_io but make get_format_handler raise AttributeError
    mock_premium_io = Mock()
    mock_premium_io.get_format_handler.side_effect = AttributeError("No such attr")
    mock_modules.__contains__ = lambda self, key: key == ".premium.premium_io"
    mock_modules.__getitem__ = lambda self, key: (
        mock_premium_io if key == ".premium.premium_io" else None
    )

    worker = QRSaverWorker(mock_qr, file_path, 10, 4)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert - Should fall back to default save
    assert blocker.args[0] == file_path
    mock_qr.save.assert_called_once()


@patch("src.workers.sys.modules")
def test_qr_saver_worker_svg_handler_returns_none(mock_modules, qtbot):
    """Test SVG save when premium handler lookup returns None."""
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.svg"

    # Mock premium_io with get_format_handler returning None
    mock_premium_io = Mock()
    mock_premium_io.get_format_handler.return_value = None
    mock_modules.__contains__ = lambda self, key: key == ".premium.premium_io"
    mock_modules.__getitem__ = lambda self, key: (
        mock_premium_io if key == ".premium.premium_io" else None
    )

    worker = QRSaverWorker(mock_qr, file_path, 10, 4)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert - Should fall back to default save when handler is None
    assert blocker.args[0] == file_path
    mock_qr.save.assert_called_once()


# --- ImageProcessingWorker Tests ---


@patch("src.workers.cv2")
def test_image_processing_worker_success(mock_cv2, qtbot):
    """
    Verify ImageProcessingWorker correctly processes a valid image.
    """
    # 1. Setup Mock Image (10x10 RGB)
    fake_img = np.zeros((10, 10, 3), dtype=np.uint8)
    mock_cv2.imread.return_value = fake_img
    mock_cv2.cvtColor.return_value = fake_img  # Pass through for simplicity

    # Mock Detection
    mock_detector = MagicMock()
    mock_detector.detectAndDecode.return_value = ("QR_DATA", None, None)
    mock_cv2.QRCodeDetector.return_value = mock_detector

    # 2. Run Worker
    worker = ImageProcessingWorker("valid_path.png")

    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # 3. Validation
    result = blocker.args[0]
    assert result["error"] is None
    assert result["qr_data"] == "QR_DATA"
    assert result["image"] is not None
    # Ensure BGR to RGB conversion was called
    mock_cv2.cvtColor.assert_called_once()


@patch("src.workers.cv2")
def test_image_processing_worker_load_failure(mock_cv2, qtbot):
    """
    Verify handling of invalid image paths (imread returns None).
    """
    mock_cv2.imread.return_value = None

    worker = ImageProcessingWorker("invalid_path.png")

    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    result = blocker.args[0]
    assert result["error"] == "Could not load image."
    assert result["image"] is None


# --- CameraDiagnosticWorker Edge Cases ---


@patch("src.workers.CameraStream")
def test_diagnostic_worker_cv2_error(MockStream, qtbot):
    """
    Verify that specific cv2.errors during probing are caught and logged,
    not crashing the thread.
    """
    # Simulate a camera that throws a cv2.error on init
    mock_stream = MockStream.return_value
    mock_stream.is_opened.side_effect = cv2.error("Internal OpenCV Error")

    worker = CameraDiagnosticWorker()

    # Run synchronously
    with qtbot.waitSignal(worker.signals.result):
        worker.run()

    # Should complete without raising exception to the test runner
    # We rely on the worker catching the exception internally


@patch("src.workers.CameraStream")
def test_diagnostic_worker_generic_exception(MockStream, qtbot):
    """
    Verify that generic exceptions during probing are caught.
    """
    # Simulate a generic Python error
    MockStream.side_effect = RuntimeError("Unexpected driver failure")

    worker = CameraDiagnosticWorker()

    with qtbot.waitSignal(worker.signals.result):
        worker.run()

    # Should complete cleanly


@patch("src.workers.CameraStream")
@patch("src.workers.config")
def test_diagnostic_worker_successful_detection(mock_config, MockStream, qtbot):
    """
    Verify successful camera detection workflow.
    """
    # Configure
    mock_config.MAX_CAMERA_INDEX_CHECK = 1
    mock_config.CAMERA_DEFAULT_WIDTH = 640
    mock_config.CAMERA_DEFAULT_HEIGHT = 480

    # Mock successful camera at index 0
    mock_stream_0 = Mock()
    mock_stream_0.is_opened.return_value = True
    mock_stream_0.read.return_value = (True, Mock())  # Successful read

    # Mock no camera at index 1
    mock_stream_1 = Mock()
    mock_stream_1.is_opened.return_value = False

    MockStream.side_effect = [mock_stream_0, mock_stream_1]

    worker = CameraDiagnosticWorker()

    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert
    results = blocker.args[0]
    assert 0 in results
    assert results[0]["available"] is True
    assert results[0]["resolution"] == (640, 480)
    assert 1 not in results  # Camera at index 1 not available
    mock_stream_0.stop.assert_called_once()
    mock_stream_1.stop.assert_called_once()


@patch("src.workers.CameraStream")
@patch("src.workers.config")
def test_diagnostic_worker_camera_stream_not_opened(mock_config, MockStream, qtbot):
    """
    Verify handling when camera stream fails to open.
    """
    mock_config.MAX_CAMERA_INDEX_CHECK = 0

    mock_stream = Mock()
    mock_stream.is_opened.return_value = False

    MockStream.return_value = mock_stream

    worker = CameraDiagnosticWorker()

    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    results = blocker.args[0]
    assert len(results) == 0  # No cameras detected
    mock_stream.stop.assert_called_once()
