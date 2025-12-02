# tests/unit/test_fps_monitor.py
"""
Unit tests for the FpsMonitor module in the camera infrastructure.
Mocks time and logger to test FPS calculation deterministically.
"""

import itertools
from unittest.mock import MagicMock, patch

import pytest

from src import config
from src.camera.fps_monitor import FpsMonitor


# Anchor: fps-monitor-fixture
@pytest.fixture
def fps_monitor(mock_time_advance):
    """Fixture for FpsMonitor instance with mocked logger.
    Depends on mock_time_advance to ensure init picks up mocked time.
    """
    mock_logger = MagicMock()
    return FpsMonitor(mock_logger, camera_src_id=0)


# Anchor: mock-time-advance
@pytest.fixture
def mock_time_advance():
    """Mocks time.time to advance on calls (0.1s step)."""
    with patch("src.camera.fps_monitor.time.time") as mock:
        # Start at 100.0s, advance by 0.1s per call
        # Initial calls for __init__ consumes 100.0
        mock.side_effect = itertools.count(start=100.0, step=0.1)
        yield mock


def test_fps_monitor_initial_state(fps_monitor, mock_time_advance):
    """Verify initial state."""
    assert fps_monitor.src_id == 0
    assert fps_monitor.frames_processed == 0
    assert fps_monitor.log_interval_s == config.FPS_LOG_INTERVAL_S
    # last_log_time is 100.0 from init
    assert fps_monitor.last_log_time == 100.0


def test_fps_monitor_tick(fps_monitor):
    """Verify frame counter increments."""
    fps_monitor.tick()
    fps_monitor.tick()
    assert fps_monitor.frames_processed == 2


def test_fps_monitor_log_and_reset(fps_monitor, mock_time_advance):
    """Test that FPS is logged correctly and state is reset."""

    # 1. Setup Time to span one full interval (10.0s)
    # The first time.time() call returns 100.0 (init)
    # To reach 110.1s (10.1s elapsed), we need to coordinate time precisely.

    # Rerun setup to control time values precisely: 100.0 (init), 110.1 (log time)
    mock_time_advance.side_effect = itertools.chain(
        [100.0], itertools.count(start=100.1, step=0.1)
    )
    # Re-instantiate to use new mock sequence (consumes 100.0 for init)
    fps_monitor = FpsMonitor(fps_monitor.logger, camera_src_id=0)
    fps_monitor.logger.info.reset_mock()

    # Simulate 100 frames
    for _ in range(100):
        fps_monitor.tick()  # Frames = 100.

    # Trigger log (time.time() returns 110.1 from mock_time_advance)
    # We must mock time.time() to return 110.1 for the check.
    mock_time_advance.side_effect = [110.1]

    # elapsed_time = 110.1 - 100.0 = 10.1
    fps_monitor.log_if_interval_passed()

    # Assertions
    # Expected FPS: 100 frames / 10.1s = 9.90 (approx)

    fps_monitor.logger.info.assert_called_once()
    logged_msg = fps_monitor.logger.info.call_args[0][0]

    assert logged_msg.startswith("Camera 0 FPS:")
    assert "9.90" in logged_msg or "9.9" in logged_msg

    # Verify reset
    assert fps_monitor.frames_processed == 0
    assert fps_monitor.last_log_time == 110.1


def test_fps_monitor_skip_log_if_interval_not_passed(fps_monitor, mock_time_advance):
    """Test that logging is skipped if the interval has not elapsed."""
    # Simulate 5 frames
    for _ in range(5):
        fps_monitor.tick()

    # Time should be 100.5s (next time.time is 100.5). Log interval is 10s.
    mock_time_advance.side_effect = [100.5]

    fps_monitor.log_if_interval_passed()

    # No log expected
    fps_monitor.logger.info.assert_not_called()
    assert fps_monitor.frames_processed == 5
    assert fps_monitor.last_log_time == 100.0
