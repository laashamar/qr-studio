# tests/unit/test_workers_image.py

"""
Supplemental unit tests for src/workers.py to close coverage gaps.
Focuses on ImageProcessingWorker and edge cases in CameraDiagnosticWorker.
"""

from unittest.mock import MagicMock, patch

import cv2
import numpy as np

from src.workers import CameraDiagnosticWorker, ImageProcessingWorker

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
