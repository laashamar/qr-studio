"""
Unit tests for the CameraStream backend.
Mocks cv2.VideoCapture to avoid hardware dependency.
"""

import itertools
from unittest.mock import MagicMock, patch

import cv2
import pytest

from src import config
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

    # Define a side effect that returns a frame, then stops the stream
    def read_side_effect():
        if stream.stopped:
            return False, None
        stream.stopped = True  # Stop after this read
        return True, "fake_frame"

    mock_capture.read.side_effect = read_side_effect

    # Run update in main thread to avoid race conditions
    with patch("src.camera_backend.time.sleep"):
        stream.update()

    # Should have stopped
    assert stream.stopped is True
    mock_capture.release.assert_called()
    mock_capture.release.assert_called()


@patch("src.camera_backend.time.sleep")
@patch("src.camera_backend.time.time")
def test_camera_stream_reconnect_logic(mock_time, mock_sleep, mock_capture):
    """Test that the stream attempts to reconnect on failure."""
    # Setup time sequence: start, loop1, loop2...
    # Provide enough time values to avoid StopIteration
    mock_time.side_effect = itertools.count(start=100.0, step=0.1)

    # Simulate stream closed initially, then fails to open 3 times (MAX_RECONNECT)
    # Each attempt might check isOpened multiple times
    mock_capture.isOpened.side_effect = [False] * 10

    stream = CameraStream(src=0)
    # We manually call update once to avoid threading complexity in this test
    # But update contains a while loop. We need to break it.
    # The loop breaks if stopped is True.
    # The reconnect logic sets stopped=True after MAX_RECONNECT_ATTEMPTS.

    stream.update()

    assert stream.stopped is True
    # Verify we tried to reconnect MAX_RECONNECT_ATTEMPTS (3) times
    # Initial check + 3 retries = 4 calls to isOpened?
    # Actually, _initialize_stream calls cv2.VideoCapture, which returns the mock.
    # The loop checks isOpened().
    assert mock_capture.isOpened.call_count >= config.MAX_RECONNECT_ATTEMPTS


@patch("src.camera_backend.time.time")
def test_camera_stream_watchdog(mock_time, mock_capture):
    """Test that the watchdog logs a warning if stream stalls."""

    # Time sequence: start, frame1 (100s), frame2 (105s - stalled > 2s)
    def time_gen():
        yield 100.0
        yield 100.0
        yield 105.0
        yield 106.0
        t = 107.0
        while True:
            yield t
            t += 0.1

    mock_time.side_effect = time_gen()

    stream = CameraStream(src=0)
    stream.logger = MagicMock()

    # CORRECTED: Use a generator to execute logic during iteration
    def frames_generator():
        # 1. Return a valid frame first
        yield (True, "frame1")

        # 2. Side effect: Set stopped=True to break the loop naturally
        stream.stopped = True

        # 3. Return a value for this call (required to avoid StopIteration
        # crashing 'read' unpacking)
        yield (False, None)

    # Assign the generator itself as the side_effect
    mock_capture.read.side_effect = frames_generator()

    # Run update in main thread (synchronous for test)
    stream.update()

    # Verify watchdog warning
    # 105.0 - 100.0 = 5.0s > 2.0s
    stream.logger.warning.assert_any_call("Watchdog: Stream stalled for 5.00s")
