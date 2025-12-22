# tests/unit/test_workers_image.py

"""Supplemental unit tests for src/workers.py to close coverage gaps.
Focuses on ImageProcessingWorker, CameraDiagnosticWorker, and QRSaverWorker.
"""

from unittest.mock import MagicMock, Mock, patch

import cv2
import numpy as np

from src.workers import (
    CameraDiagnosticWorker,
    ImageProcessingWorker,
    QRGeneratorWorker,
    QRSaverWorker,
)

# --- QRGeneratorWorker Tests ---


@patch("src.services.feature_manager.get_feature_manager")
def test_qr_generator_worker_premium_missing(mock_get_manager, qtbot):
    """Verify QRGeneratorWorker error on missing premium provider.

    Ensures that missing premium features cause an error, not a silent failure.
    """
    # Arrange
    content = "Premium Content"
    error_level = "H"
    scale = 10
    border = 4

    # Setup FeatureManager to return None for provider
    mock_manager = Mock()
    mock_get_manager.return_value = mock_manager
    mock_manager.get_provider.return_value = None

    worker = QRGeneratorWorker(content, error_level, scale, border)

    # Act & Assert
    with qtbot.waitSignal(worker.signals.error) as blocker:
        worker.run()

    # Validate error signal content
    # Signal emits (exctype, value, traceback)
    error_tuple = blocker.args[0]
    assert error_tuple[0] is RuntimeError
    assert (
        str(error_tuple[1])
        == "Premium features (High Error Correction) are not active."
    )

    # result signal should NOT be emitted
    # (We can't easily assert "not emitted" unless we set a short timeout/expect
    # TimeoutError, but the error signal presence confirms the exception path).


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


@patch("src.services.feature_manager.get_feature_manager")
def test_qr_saver_worker_svg_with_premium_handler(mock_get_manager, qtbot):
    """Test SVG save with premium provider available."""
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.svg"
    scale = 10
    border = 4

    # Mock FeatureManager and Provider
    mock_manager = Mock()
    mock_provider = Mock()
    mock_get_manager.return_value = mock_manager
    mock_manager.get_provider.return_value = mock_provider

    worker = QRSaverWorker(mock_qr, file_path, scale, border)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert
    assert blocker.args[0] == file_path
    # Should call provider.save_premium_file
    mock_provider.save_premium_file.assert_called_once_with(
        mock_qr, file_path, scale, border, dark="black", light="white"
    )
    # Standard save should NOT be called
    mock_qr.save.assert_not_called()


@patch("src.services.feature_manager.get_feature_manager")
def test_qr_saver_worker_svg_without_premium(mock_get_manager, qtbot):
    """Test SVG save falls back to default settings if provider is missing
    (or handled by default save if provider doesn't exist, though typically
    SVG is premium-only, but logic allows fall-through?
    Actually, workers.py falls through if provider is None.
    Segno save supports SVG native too, so valid fallback).
    """
    # Arrange
    mock_qr = Mock()
    file_path = "test_output.svg"
    scale = 10
    border = 4

    # Provider is None
    mock_manager = Mock()
    mock_get_manager.return_value = mock_manager
    mock_manager.get_provider.return_value = None

    worker = QRSaverWorker(mock_qr, file_path, scale, border)

    # Act
    with qtbot.waitSignal(worker.signals.result) as blocker:
        worker.run()

    # Assert
    assert blocker.args[0] == file_path
    # Should fall back to standard QR save (which supports SVG via Segno)
    mock_qr.save.assert_called_once()


# Removed stale tests:
# - test_qr_saver_worker_svg_handler_import_error
# - test_qr_saver_worker_svg_handler_attribute_error
# - test_qr_saver_worker_svg_handler_returns_none
# These tested generic exception handling of valid module loading which is now
# encapsulated in FeatureManager or Provider. The worker just sees Provider or None.


# --- ImageProcessingWorker Tests ---


@patch("src.workers.cv2")
def test_image_processing_worker_success(mock_cv2, qtbot):
    """Verify ImageProcessingWorker correctly processes a valid image."""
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
    """Verify handling of invalid image paths (imread returns None)."""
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
    """Verify that specific cv2.errors during probing are caught and logged,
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
    """Verify that generic exceptions during probing are caught."""
    # Simulate a generic Python error
    MockStream.side_effect = RuntimeError("Unexpected driver failure")

    worker = CameraDiagnosticWorker()

    with qtbot.waitSignal(worker.signals.result):
        worker.run()

    # Should complete cleanly


@patch("src.workers.CameraStream")
@patch("src.workers.config")
def test_diagnostic_worker_successful_detection(mock_config, MockStream, qtbot):
    """Verify successful camera detection workflow."""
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
    """Verify handling when camera stream fails to open."""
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
