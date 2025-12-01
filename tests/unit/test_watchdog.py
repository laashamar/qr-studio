# tests/unit/test_watchdog.py
"""
Unit tests for the Watchdog module in the camera infrastructure.
Mocks time to test stalling detection deterministically.
"""

import itertools
from unittest.mock import MagicMock, patch

import pytest

from src import config
from src.camera.watchdog import Watchdog


# Anchor: watchdog-fixture
@pytest.fixture
def watchdog(mock_time_advance):
    """Fixture for Watchdog instance with mocked logger.
    Depends on mock_time_advance to ensure init picks up mocked time.
    """
    mock_logger = MagicMock()
    return Watchdog(mock_logger)


# Anchor: mock-time-advance
@pytest.fixture
def mock_time_advance():
    """Mocks time.time to advance on calls using itertools.count (1.0s step)."""
    with patch("src.camera.watchdog.time.time") as mock:
        # Start at 100.0s, advance by 1.0 second per call
        # Initial calls for __init__ consumes 100.0
        mock.side_effect = itertools.count(start=100.0, step=1.0)
        yield mock


def test_watchdog_initial_state(watchdog, mock_time_advance):
    """Verify initial state after init."""
    # Ensure initial last_frame_time is the first value from iterator (100.0)
    assert watchdog.last_frame_time == 100.0
    assert watchdog.timeout_s == config.WATCHDOG_TIMEOUT_MS / 1000.0


def test_watchdog_no_warn_if_fresh(watchdog, mock_time_advance):
    """Test no warning if time elapsed is less than timeout (2.0s)."""
    # Current time advanced to 101.0 (1.0s elapsed)
    watchdog.check_and_warn(camera_src_id=0)

    watchdog.logger.warning.assert_not_called()
    assert watchdog.last_frame_time == 100.0


def test_watchdog_warn_and_reset_to_prevent_spam(watchdog, mock_time_advance):
    """Test warning is logged and timer is semi-reset if stalling."""
    # Advance time mock and explicitly set next return to 103.0
    # (3.0s elapsed > 2.0s timeout)
    # 100.0 (init), ensure next call yields 103.0 for deterministic behavior
    mock_time_advance.side_effect = itertools.chain(
        [103.0], itertools.count(start=104.0, step=1.0)
    )
    watchdog.check_and_warn(camera_src_id=0)

    # Check that warning was logged
    watchdog.logger.warning.assert_called_once()
    expected_warning = "Watchdog: Camera 0 stream stalled for 3.00s"
    assert expected_warning in watchdog.logger.warning.call_args[0][0]

    # Check that last_frame_time was reset to prevent immediate re-warning
    # Expected reset: 103.0 (current_time) - 2.0 (timeout) + 0.1 = 101.1
    assert watchdog.last_frame_time == 101.1

    # Call again immediately (next time.time is 104.0)
    # Elapsed time since 101.1 is 2.9s. Should warn again.
    watchdog.check_and_warn(camera_src_id=0)
    assert watchdog.logger.warning.call_count == 2


def test_watchdog_reset_timer(watchdog, mock_time_advance):
    """Verify manual reset of timer."""
    # Current time advanced to 101.0
    watchdog.reset_timer()
    assert watchdog.last_frame_time == 101.0

    # Advance time to 104.0 (3s elapsed)
    list(itertools.islice(mock_time_advance, 2))

    # Next call (104.0) should not warn because reset_timer updated last_frame_time
    watchdog.check_and_warn(camera_src_id=0)
    watchdog.logger.warning.assert_not_called()
