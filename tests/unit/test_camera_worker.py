# tests/unit/test_camera_worker.py

"""
Unit tests for CameraWorker.
Tests frame capture, QR detection, and error handling with mocked OpenCV.
"""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from src.camera.worker import CameraWorker


# Anchor: cv2-mock-fixture
@pytest.fixture
def mock_cv2():
    """
    Fixture to mock cv2 members globally for the test session.
    Returns the mocked cv2 module.
    """
    with patch("src.camera.worker.cv2") as mock_cv:
        # Define constants needed for cvtColor
        mock_cv.COLOR_BGR2RGB = 4
        yield mock_cv


# Anchor: camera-worker-init
def test_camera_worker_initialization(mock_cv2):
    """
    Verify that CameraWorker initializes with the correct default state.
    """
    worker = CameraWorker(camera_index=1)
    assert worker.camera_index == 1
    assert worker.is_running is True
    assert worker.signals is not None


# Anchor: camera-worker-success
def test_camera_worker_run_success(qtbot, mock_cv2):
    """
    Test the main loop of CameraWorker.
    Simulates reading a frame and detecting a QR code.
    """
    # 1. Setup Mock for VideoCapture
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True

    # Create a dummy black frame (100x100 pixels, 3 channels) for capture
    dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)

    # Create a separate dummy frame for the RGB conversion result
    # This prevents aliasing issues and ensures QImage gets a clean C-contiguous array
    dummy_rgb = np.zeros((100, 100, 3), dtype=np.uint8)

    # IMPORTANT: Mock cvtColor to return the numpy array
    mock_cv2.cvtColor.return_value = dummy_rgb

    # Configure read() to return the frame once, then ensure loop exit logic
    # handled inside side_effect
    mock_cap.read.side_effect = [(True, dummy_frame), (False, None)]

    mock_cv2.VideoCapture.return_value = mock_cap

    # 2. Mock the vision module used by worker
    # We mock src.camera.worker.vision so we don't rely on the real vision logic
    # or its internal cv2 usage.
    with patch("src.camera.worker.vision") as mock_vision:
        # detect_qr returns (data, bbox)
        dummy_bbox = np.array([[[0, 0], [10, 0], [10, 10], [0, 10]]], dtype=np.float32)
        mock_vision.detect_qr.return_value = ("TEST_QR", dummy_bbox)

        # draw_bounding_box returns the frame (pass-through for test)
        mock_vision.draw_bounding_box.return_value = dummy_frame

        # 3. Instantiate Worker
        worker = CameraWorker(camera_index=0)

        # 4. Use qtbot to block and wait for signals
        # We expect 'code_detected' (string) and 'frame_captured' (QImage)
        # Raising timeout to 5000ms just to be safe on slower CI runners
        with qtbot.waitSignals(
            [worker.signals.code_detected, worker.signals.frame_captured], timeout=5000
        ) as blocker:
            worker.run()

        # 5. Assertions
        assert blocker.signal_triggered

        # Check signal payloads if accessible
        mock_cv2.VideoCapture.assert_called_with(0)
        mock_vision.detect_qr.assert_called()
        mock_cv2.cvtColor.assert_called()

        # Verify draw_bounding_box was called
        assert mock_vision.draw_bounding_box.called


# Anchor: camera-worker-open-failure
def test_camera_worker_camera_failure(qtbot, mock_cv2):
    """
    Test that CameraWorker emits an error signal if the camera cannot be opened.
    """
    # Simulate failed camera open
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = False
    mock_cv2.VideoCapture.return_value = mock_cap

    worker = CameraWorker()

    with qtbot.waitSignal(worker.signals.error, timeout=1000) as blocker:
        worker.run()

    error_payload = blocker.args[0]
    # Expecting tuple: (ExceptionType, ErrorMessage, Traceback/Context)
    assert "Could not open camera" in str(error_payload[1])


# Anchor: camera-worker-exception
def test_camera_worker_exception_handling(qtbot, mock_cv2):
    """
    Test that exceptions raised during the run loop are caught and emitted.
    """
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    # Raise an arbitrary exception during read
    mock_cap.read.side_effect = RuntimeError("Simulated Crash")
    mock_cv2.VideoCapture.return_value = mock_cap

    # Mock detector to avoid issues before read is called
    mock_cv2.QRCodeDetector.return_value = MagicMock()

    worker = CameraWorker()

    with qtbot.waitSignal(worker.signals.error, timeout=1000) as blocker:
        worker.run()

    # Verify RuntimeError was caught
    error_tuple = blocker.args[0]
    assert error_tuple[0] is RuntimeError
    assert "Simulated Crash" in str(error_tuple[1])


# Anchor: camera-worker-stop
def test_camera_worker_stop(mock_cv2):
    """
    Test that stop() sets the running flag to False.
    """
    worker = CameraWorker()
    assert worker.is_running is True

    worker.stop()
    assert worker.is_running is False
