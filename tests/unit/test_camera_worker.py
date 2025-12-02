# tests/unit/test_camera_worker.py
"""
Unit tests for CameraWorker.
Tests frame capture, QR detection, and error handling by mocking cv2.VideoCapture.
"""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

# Import CameraWorker which is under test
from src.camera.worker import CameraWorker


# Fixture to mock cv2 globally for the test module
@pytest.fixture
def mock_cv2():
    """Mocks cv2 members to avoid real I/O and errors during color conversion."""
    with patch("src.camera.worker.cv2") as mock_cv:
        # Define constants needed for cvtColor
        mock_cv.COLOR_BGR2RGB = 4
        yield mock_cv


# Anchor: camera-worker-init
def test_camera_worker_initialization(mock_cv2):
    """Verifies that CameraWorker initializes correctly."""
    worker = CameraWorker(camera_index=1)
    assert worker.camera_index == 1
    assert worker.is_running is True
    assert worker.signals is not None


# Anchor: camera-worker-success
def test_camera_worker_run_success(qtbot, mock_cv2):
    """
    Tests the main loop of CameraWorker by mocking cv2.VideoCapture.
    Ensures clean synchronous shutdown.
    """
    # 1. Setup mock instance for VideoCapture
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_cv2.VideoCapture.return_value = mock_cap

    # Setup dummy images and color conversion
    dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)
    dummy_rgb = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_cv2.cvtColor.return_value = dummy_rgb

    # 2. Control the synchronous loop via mock_cap.read().
    # We want two successful reads, then a shutdown.
    read_sequence = [
        (True, dummy_frame),  # First image (QR detected)
        (True, dummy_frame),  # Second image (no detection)
        (False, None),  # Shutdown
    ]

    # Use iter and next() to control the sequence in the synchronous loop
    read_calls = iter(read_sequence)
    mock_cap.read.side_effect = lambda: next(read_calls)

    # 3. Mock the vision module
    with patch("src.camera.worker.vision") as mock_vision:
        dummy_bbox = np.array([[[0, 0], [10, 0], [10, 10], [0, 10]]], dtype=np.float32)
        mock_vision.detect_qr.side_effect = [
            ("TEST_QR", dummy_bbox),  # Detection on first frame
            (None, None),  # No detection on second frame
        ]
        mock_vision.draw_bounding_box.return_value = dummy_frame

        # 4. Run Worker synchronously (worker.run() calls worker.work())
        worker = CameraWorker(camera_index=0)
        worker.signals = MagicMock()  # Mock signals to check calls

        try:
            worker.work()
        except StopIteration:
            # Expected shutdown mechanism for the synchronous test (iterator is empty)
            pass
        except Exception as e:
            pytest.fail(f"Worker.work() failed unexpectedly: {e}")

    # 5. Verification

    # Check that VideoCapture was released
    mock_cap.release.assert_called_once()

    # Check that detection logic was called twice
    assert mock_vision.detect_qr.call_count == 2

    # Check that QR code signal was emitted exactly once
    worker.signals.code_detected.emit.assert_called_once_with("TEST_QR")

    # Check that two images were sent to UI (two frames were processed)
    assert worker.signals.frame_captured.emit.call_count == 2


# Anchor: camera-worker-open-failure
def test_camera_worker_camera_failure(qtbot, mock_cv2):
    """
    Tests that CameraWorker raises an error if camera cannot be opened.
    """
    # Simulate that camera fails to open
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = False
    mock_cv2.VideoCapture.return_value = mock_cap

    worker = CameraWorker()
    worker.signals = MagicMock()  # Mock signals for synchronous execution

    # Expect worker.work() to raise the exception
    with pytest.raises(Exception, match="Could not open camera"):
        worker.work()


# Anchor: camera-worker-exception
def test_camera_worker_exception_handling(qtbot, mock_cv2):
    """
    Tests that exceptions occurring in the loop are caught by SafeRunnable
    and sent via signal.
    """
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_cv2.VideoCapture.return_value = mock_cap

    # Mock cvtColor to return a valid numpy array for the first successful frame
    dummy_rgb = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_cv2.cvtColor.return_value = dummy_rgb

    # Simulate a crash during reading
    # Use a mutable counter to simulate success then failure
    call_count = [0]

    def side_effect_func(*args, **kwargs):
        if call_count[0] == 0:
            call_count[0] += 1
            return (True, np.zeros((100, 100, 3), dtype=np.uint8))
        raise RuntimeError("Simulated Crash")

    mock_cap.read.side_effect = side_effect_func

    # Mock vision to avoid side effects
    with patch("src.camera.worker.vision") as mock_vision:
        mock_vision.detect_qr.return_value = (None, None)
        mock_vision.draw_bounding_box.return_value = np.zeros(
            (100, 100, 3), dtype=np.uint8
        )

        worker = CameraWorker()

        # Run worker.run() and wait for error signal from SafeRunnable
        with qtbot.waitSignal(worker.signals.error, timeout=1000) as blocker:
            worker.run()

        # Verify that RuntimeError was caught and sent
        error_tuple = blocker.args[0]
        assert error_tuple[0] is RuntimeError
        assert "Simulated Crash" in str(error_tuple[1])

        # Verify that cleanup was called
        mock_cap.release.assert_called_once()


# Anchor: camera-worker-stop
def test_camera_worker_stop(mock_cv2):
    """
    Tests that stop() sets is_running to False.
    """
    worker = CameraWorker()
    assert worker.is_running is True

    worker.stop()
    assert worker.is_running is False
