"""
Unit tests for the CameraStream backend.
Mocks cv2.VideoCapture to avoid hardware dependency.
"""

import itertools
import unittest
from unittest.mock import MagicMock, patch

import cv2
import pytest

from src import config
from src.camera_backend import CameraStream


# Anchor: camera-backend-mock-capture
@pytest.fixture
def mock_capture():
    """Mocks cv2.VideoCapture."""
    with patch("cv2.VideoCapture") as mock:
        cap_instance = mock.return_value
        cap_instance.isOpened.return_value = True
        cap_instance.read.return_value = (True, "fake_frame")
        yield cap_instance


# Anchor: camera-backend-init
def test_camera_stream_initialization(mock_capture):
    """Test that CameraStream initializes correctly."""
    stream = CameraStream(src=0)

    assert stream.src == 0
    assert stream.grabbed is True
    assert stream.frame == "fake_frame"
    assert stream.stopped is False
    mock_capture.set.assert_any_call(cv2.CAP_PROP_FRAME_WIDTH, 640)
    mock_capture.set.assert_any_call(cv2.CAP_PROP_FRAME_HEIGHT, 480)


# Anchor: camera-backend-start-stop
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


# Anchor: camera-backend-read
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


# Anchor: camera-backend-reconnect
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


# Anchor: camera-backend-watchdog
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


# Anchor: camera-backend-empty-frames
@patch("src.camera_backend.time.time")
def test_camera_stream_empty_frame_handling(mock_time, mock_capture):
    """Test that consecutive empty frames trigger a warning and release."""
    # Mock time to avoid watchdog trigger
    mock_time.side_effect = itertools.count(start=100.0, step=0.1)

    # Simulate frames: valid, then many empty
    # We need MAX_EMPTY_FRAMES + 1 empty frames to trigger warning
    frames = [(True, "valid")] + [(False, None)] * (config.MAX_EMPTY_FRAMES + 2)

    def frames_gen():
        for f in frames:
            yield f
        # Stop stream after processing frames
        stream.stopped = True
        yield (False, None)

    mock_capture.read.side_effect = frames_gen()

    stream = CameraStream(src=0)
    stream.logger = MagicMock()

    # Run update
    stream.update()

    # Verify warning for consecutive empty frames
    stream.logger.warning.assert_any_call(
        f"Consecutive empty frames: {config.MAX_EMPTY_FRAMES + 1}"
    )
    # Verify release was called (recovery sequence)
    assert mock_capture.release.call_count >= 1


# Anchor: camera-backend-fps-logging
@patch("src.camera_backend.time.time")
def test_camera_stream_fps_logging(mock_time, mock_capture):
    """Test that FPS is logged at intervals."""
    # Time sequence: start, frame1...frameN, log_time
    # We want to simulate enough frames to pass FPS_LOG_INTERVAL_S

    # We need to ensure we have enough frames to cover the interval
    # and enough time values for all the calls in the loop.
    # Calls per loop:
    # 1. time.time() for watchdog check (current_time)
    # 2. time.time() for FPS check (current_time - last_fps_log_time)
    #    -> Wait, loop uses same current_time var

    # So 1 call per loop iteration.
    # Plus 2 calls at init (last_frame_time, last_fps_log_time).

    # We want current_time to advance.
    # Let's use itertools.count to simulate time advancing on every call
    # This ensures we never run out of values and time always moves forward.
    # We need to make sure the step is small enough to not trigger watchdog (2s),
    # but large enough to reach FPS interval (10s) reasonably quickly.
    # Step 0.1s is safe.

    mock_time.side_effect = itertools.count(start=100.0, step=0.1)

    mock_capture.read.return_value = (True, "frame")

    stream = CameraStream(src=0)
    stream.logger = MagicMock()

    # We need to stop the loop after enough time has passed.
    # FPS interval is 10s. With 0.1s step, that's ~100 iterations.
    # Let's run for 150 frames to be safe.

    frame_count = 150

    # Side effect to stop the stream after frame_count
    def read_side_effect():
        if mock_capture.read.call_count > frame_count:
            stream.stopped = True
            return False, None
        return True, "frame"

    mock_capture.read.side_effect = read_side_effect

    stream.update()

    # Verify FPS log
    # We expect at least one info log about FPS
    # "Camera 0 FPS: ..."
    stream.logger.info.assert_any_call(unittest.mock.ANY)
    # Check if any call message starts with "Camera 0 FPS:"
    found = False
    for call in stream.logger.info.call_args_list:
        if str(call.args[0]).startswith(f"Camera {stream.src} FPS:"):
            found = True
            break
    assert found
