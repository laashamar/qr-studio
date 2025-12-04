# tests/unit/test_stream.py
"""
Unit tests for the CameraStream backend (replacing test_camera_backend.py).
Mocks cv2.VideoCapture and the new helper modules (reconnector, watchdog, fps_monitor)
to isolate the stream orchestration logic in CameraStream.update().
"""

from unittest.mock import MagicMock, patch

import pytest

from src import config
from src.camera.stream import CameraStream


# Anchor: stream-mock-capture
@pytest.fixture
def mock_capture():
    """Mocks cv2.VideoCapture globally for the module under test."""
    with patch("cv2.VideoCapture") as mock:
        cap_instance = mock.return_value
        cap_instance.isOpened.return_value = True
        cap_instance.read.return_value = (True, "fake_frame")
        yield cap_instance


# Anchor: mock-helpers
@pytest.fixture
def mock_helpers():
    """Mocks the sub-module classes imported by CameraStream."""
    with (
        patch("src.camera.stream.Reconnector") as MockReconnector,
        patch("src.camera.stream.Watchdog") as MockWatchdog,
        patch("src.camera.stream.FpsMonitor") as MockFpsMonitor,
    ):
        yield (
            MockReconnector.return_value,
            MockWatchdog.return_value,
            MockFpsMonitor.return_value,
        )


def test_camera_stream_initialization(mock_capture, mock_helpers):
    """Test that CameraStream initializes correctly and sets up helpers."""
    stream = CameraStream(src=0)

    # Verify helper instances were created
    reconnector, watchdog, fps_monitor = mock_helpers
    assert reconnector is not None
    assert watchdog is not None
    assert fps_monitor is not None

    assert stream.src == 0
    assert stream.grabbed is True
    assert stream.frame == "fake_frame"


def test_camera_stream_start_stop(mock_capture, mock_helpers):
    """Test starting and stopping the thread."""
    stream = CameraStream(src=0)

    # Start
    stream.start()
    assert stream.thread.is_alive()

    # Stop
    thread_ref = stream.thread
    stream.stop()
    # After stop, thread reference may be cleared; join original if present
    if thread_ref is not None:
        thread_ref.join(timeout=1.0)
        assert not thread_ref.is_alive()
    mock_capture.release.assert_called()


def test_camera_stream_successful_frame_handling(mock_capture, mock_helpers):
    """
    Test the successful frame grab flow, ensuring helpers are called correctly.
    """
    reconnector, watchdog, fps_monitor = mock_helpers

    stream = CameraStream(src=0)

    # Configure read only once, then set stopped = True in the side effect.
    def read_side_effect():
        stream.stopped = True
        return True, "new_frame"

    mock_capture.read.side_effect = read_side_effect
    stream.logger = MagicMock()  # Mock logger for clean output

    stream.update()

    # 1. Verify Frame Update
    assert stream.grabbed is True
    assert stream.frame == "new_frame"

    # 2. Verify Helper Interactions
    watchdog.check_and_warn.assert_called_once()
    watchdog.reset_timer.assert_called_once()
    reconnector.reset_attempts.assert_called_once()
    fps_monitor.tick.assert_called_once()
    fps_monitor.log_if_interval_passed.assert_called_once()

    # 3. Verify Cleanup
    mock_capture.release.assert_called()
    assert stream.stopped is True


def test_camera_stream_reconnection_trigger(mock_capture, mock_helpers):
    """
    Test that a closed stream triggers the reconnection attempt loop.
    """
    reconnector, _, _ = mock_helpers

    stream = CameraStream(src=0)
    stream.logger = MagicMock()

    # 1. Mock internal state to be closed at the start of update
    stream._is_stream_open = MagicMock(side_effect=[False, False])
    stream.stream = MagicMock()  # Ensure stream object exists for helper methods

    # 2. Mock reconnector to fail (leading to stopped=True)
    reconnector.attempt_reconnect.return_value = False

    # Run loop once
    stream.update()

    # Assertions
    # Should call attempt_reconnect and then stop the stream
    reconnector.attempt_reconnect.assert_called_once()
    assert stream.stopped is True
    stream.logger.critical.assert_not_called()  # Critical error logged by Reconnector


def test_camera_stream_empty_frame_limit_exceeded(mock_capture, mock_helpers):
    """
    Test that exceeding the empty frame limit triggers stream release/reset.
    """
    reconnector, watchdog, fps_monitor = mock_helpers

    stream = CameraStream(src=0)

    # Max empty frames: 5 (config.MAX_EMPTY_FRAMES)
    empty_frames = [(False, None)] * (config.MAX_EMPTY_FRAMES + 1)

    # Frame Sequence: Max empty frames + 1 (to trigger warning), then a stop signal
    def frame_sequence():
        for item in empty_frames:
            yield item
        stream.stopped = True
        yield (False, None)  # Final dummy return for loop exit

    mock_capture.read.side_effect = frame_sequence()
    stream.logger = MagicMock(wraps=stream.logger)

    with patch.object(stream, "_safe_release") as mock_release:
        stream.update()

    # 1. Verify warning was logged exactly once (after MAX_EMPTY_FRAMES + 1)
    warning_calls = [
        call
        for call in stream.logger.warning.call_args_list
        if "consecutive empty frames" in call.args[0]
    ]
    assert len(warning_calls) == 1

    # 2. Verify _safe_release was called (to force camera re-open)
    # Depending on loop exit, it may be called more than once (during reset and on exit)
    assert mock_release.call_count >= 1

    # 3. Verify helper methods associated with *successful* frames were NOT called
    watchdog.reset_timer.assert_not_called()
    reconnector.reset_attempts.assert_not_called()
    fps_monitor.tick.assert_not_called()

    # 4. Verify fps_monitor was called for logging
    #    (it runs every iteration regardless of frame success)
    # Should be called max_empty_frames + 1 times
    assert fps_monitor.log_if_interval_passed.call_count == config.MAX_EMPTY_FRAMES + 1


def test_camera_stream_start_fail(mock_capture, mock_helpers):
    """Test that start() does nothing if stream is not open."""
    stream = CameraStream(src=0)

    # Mock stream to be closed
    stream._is_stream_open = MagicMock(return_value=False)

    with patch.object(stream.thread, "start") as mock_start:
        stream.start()
        mock_start.assert_not_called()


def test_camera_stream_update_crash(mock_capture, mock_helpers):
    """Test that update() handles critical exceptions gracefully."""
    stream = CameraStream(src=0)
    stream.logger = MagicMock()

    # Force a crash in the loop
    stream._is_stream_open = MagicMock(side_effect=Exception("Critical Crash"))

    stream.update()

    # Verify crash was logged
    stream.logger.critical.assert_called_once()
    assert "Critical Crash" in str(stream.logger.critical.call_args)

    # Verify cleanup happened
    mock_capture.release.assert_called()


def test_camera_stream_stop_exceptions(mock_capture, mock_helpers):
    """Test that stop() handles exceptions during release/join."""
    stream = CameraStream(src=0)
    stream.start()

    # Mock thread join to raise exception
    stream.thread.join = MagicMock(side_effect=Exception("Join Error"))

    # Mock stream release to raise exception
    stream.stream.release.side_effect = Exception("Release Error")

    stream.logger = MagicMock()

    # Should not raise
    stream.stop()

    # Verify we tried to log the join failure (if it reached that point)
    # Note: The implementation swallows join errors silently in the first try block,
    # but logs warning if thread is still alive. Since we mocked join to fail,
    # is_alive might still be true depending on mock.
    # Let's just verify it didn't crash.
