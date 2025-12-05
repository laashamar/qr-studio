# tests/unit/test_camera_worker.py

from unittest.mock import patch

import numpy as np
import pytest
from PySide6.QtGui import QImage

from src.camera.worker import CameraWorker


@pytest.fixture
def camera_worker():
    """Fixture to create a CameraWorker instance."""
    worker = CameraWorker(camera_index=0)
    yield worker
    worker.stop()


def test_initialization(camera_worker):
    """Verify worker initializes with correct default state."""
    assert camera_worker.camera_index == 0
    assert camera_worker.is_running is True
    assert camera_worker.signals is not None


@patch("src.camera.worker.CameraStream")
@patch("src.camera.worker.vision")
def test_work_loop_frame_capture(mock_vision, mock_stream_cls, camera_worker, qtbot):
    """Verify the work loop captures frames and emits signals."""
    # Setup mocks
    mock_stream = mock_stream_cls.return_value

    # Create a dummy frame (100x100 black image)
    dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)

    # Configure stream.read() to return (True, dummy_frame) once, then stop the worker
    def side_effect_read():
        if camera_worker.is_running:
            # Stop after one successful read to exit the loop in the test
            camera_worker.stop()
            return True, dummy_frame
        return False, None

    mock_stream.read.side_effect = side_effect_read

    # Mock vision detection to return nothing
    mock_vision.detect_qr.return_value = (None, None)

    # Watch for signals
    with qtbot.waitSignal(
        camera_worker.signals.frame_captured, timeout=1000
    ) as blocker:
        camera_worker.work()

    # Verify stream interactions
    mock_stream_cls.assert_called_once()
    mock_stream.start.assert_called_once()
    mock_stream.stop.assert_called_once()

    # Verify signal emission
    assert isinstance(blocker.args[0], QImage)


@patch("src.camera.worker.CameraStream")
@patch("src.camera.worker.vision")
def test_work_loop_qr_detection(mock_vision, mock_stream_cls, camera_worker, qtbot):
    """Verify the work loop emits code_detected when a QR code is found."""
    # Setup mocks
    mock_stream = mock_stream_cls.return_value
    dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)

    # Configure stream to return one frame then stop
    def side_effect_read():
        camera_worker.stop()
        return True, dummy_frame

    mock_stream.read.side_effect = side_effect_read

    # Mock vision to return a detected code
    mock_vision.detect_qr.return_value = ("TEST_QR_CODE", [1, 2, 3, 4])
    mock_vision.draw_bounding_box.return_value = dummy_frame

    # Watch for signals
    # Watch for signals
    with qtbot.waitSignal(camera_worker.signals.code_detected, timeout=1000) as blocker:
        camera_worker.work()

    assert blocker.args[0] == "TEST_QR_CODE"

    # Verify vision calls
    mock_vision.detect_qr.assert_called_once_with(dummy_frame)
    mock_vision.draw_bounding_box.assert_called_once()


@patch("src.camera.worker.CameraStream")
def test_stop_method(mock_stream_cls, camera_worker):
    """Verify stop() sets is_running to False."""
    assert camera_worker.is_running is True
    camera_worker.stop()
    assert camera_worker.is_running is False


@patch("src.camera.worker.CameraStream")
def test_stream_read_failure_handling(mock_stream_cls, camera_worker):
    """Verify worker handles stream read failures gracefully."""
    mock_stream = mock_stream_cls.return_value

    # Configure read to return False (failure) then stop
    # We need to simulate a few failures to hit the sleep/continue path
    # then stop the worker to exit the loop

    call_count = 0

    def side_effect_read():
        nonlocal call_count
        call_count += 1
        if call_count >= 2:
            camera_worker.stop()
        return False, None

    mock_stream.read.side_effect = side_effect_read

    # We patch src.camera.worker.time to ensure we mock the module's reference
    with patch("src.camera.worker.time") as mock_time:
        camera_worker.work()

        # Should have slept when read failed
        assert mock_time.sleep.called
