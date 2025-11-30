# tests/unit/test_camera_backend.py

"""
Unit tests for the CameraStream backend.
Mocks cv2.VideoCapture to avoid hardware dependency.
"""

import time
from unittest.mock import patch

import cv2
import pytest

from src.camera_backend import CameraStream


@pytest.fixture
def mock_capture():
    """Mocks cv2.VideoCapture."""
    with patch("cv2.VideoCapture") as mock:
        cap_instance = mock.return_value
        cap_instance.isOpened.return_value = True
        cap_instance.read.return_value = (True, "fake_frame")
        yield cap_instance


def test_camera_stream_initialization(mock_capture):
    """Test that CameraStream initializes correctly."""
    stream = CameraStream(src=0)

    assert stream.src == 0
    assert stream.grabbed is True
    assert stream.frame == "fake_frame"
    assert stream.stopped is False
    mock_capture.set.assert_any_call(cv2.CAP_PROP_FRAME_WIDTH, 640)
    mock_capture.set.assert_any_call(cv2.CAP_PROP_FRAME_HEIGHT, 480)


def test_camera_stream_start_stop(mock_capture):
    """Test starting and stopping the thread."""
    stream = CameraStream(src=0)

    # Start
    stream.start()
    assert stream.thread.is_alive()

    # Stop
    stream.stop()
    stream.thread.join(timeout=1.0)
    assert not stream.thread.is_alive()
    mock_capture.release.assert_called()


def test_camera_stream_read(mock_capture):
    """Test reading frames."""
    stream = CameraStream(src=0)
    ret, frame = stream.read()
    assert ret is True
    assert frame == "fake_frame"


def test_camera_stream_update_loop(mock_capture):
    """Test the update loop logic."""
    stream = CameraStream(src=0)

    # Mock read to return False eventually to simulate disconnection
    mock_capture.read.side_effect = [(True, "frame1"), (True, "frame2"), (False, None)]

    stream.start()
    time.sleep(0.1)  # Give thread time to run

    # Should have stopped automatically when read returned False
    assert stream.stopped is True
    mock_capture.release.assert_called()
