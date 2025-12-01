# tests/unit/test_memory_leaks.py

"""
Unit tests for memory leak detection, focusing on camera stream cleanup.
"""

import gc
from unittest.mock import MagicMock, patch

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


def test_camera_stream_thread_cleanup(mock_capture):
    """Test that camera stream properly cleans up thread and capture resources."""
    # Create and start the camera stream
    stream = CameraStream(src=0)
    stream.start()

    # Verify thread is running
    assert stream.thread.is_alive()

    # Stop the stream
    stream.stop()

    # Force garbage collection before measuring
    gc.collect()

    # Verify thread is stopped
    assert not stream.thread.is_alive(), "Camera thread should be stopped after cleanup"

    # Verify release was called on capture
    mock_capture.release.assert_called()

    # Cleanup references
    stream = None

    # Force garbage collection
    gc.collect()
