# tests/unit/test_reconnection.py
"""
Unit tests for the Reconnector module in the camera infrastructure.
Mocks time and logger to test reconnection logic deterministically.
"""

from unittest.mock import MagicMock, patch

import pytest

from src import config
from src.camera.reconnection import Reconnector


# Anchor: reconnector-fixture
@pytest.fixture
def reconnector():
    """Fixture for Reconnector instance."""
    mock_logger = MagicMock()
    return Reconnector(mock_logger, camera_src_id=99)


# Anchor: mock-time-sleep
@pytest.fixture
def mock_time_sleep():
    """Mocks time.sleep globally for the module under test."""
    with patch("src.camera.reconnection.time.sleep") as mock:
        yield mock


def test_attempt_reconnect_success(reconnector, mock_time_sleep):
    """Test that reconnection succeeds and resets attempts."""
    init_callback = MagicMock(return_value=True)
    reconnector.reconnect_attempts = 1  # Already failed once

    # Second attempt (should succeed)
    success = reconnector.attempt_reconnect(init_callback)

    assert success is True
    assert reconnector.reconnect_attempts == 0
    init_callback.assert_called_once()
    reconnector.logger.error.assert_called_once()  # Log attempt
    reconnector.logger.info.assert_called_once()  # Log success
    mock_time_sleep.assert_called_once()


def test_attempt_reconnect_failure_until_max_attempts(reconnector, mock_time_sleep):
    """Test that reconnection fails but stops trying after max attempts."""
    init_callback = MagicMock(return_value=False)

    # Simulate failed attempts up to MAX_RECONNECT_ATTEMPTS
    for i in range(1, config.MAX_RECONNECT_ATTEMPTS + 1):
        success = reconnector.attempt_reconnect(init_callback)
        assert success is False
        assert reconnector.reconnect_attempts == i

    # The last attempt in the loop sets the state for failure,
    # and the next call logs the critical error and returns False.
    reconnector.logger.critical.assert_not_called()

    # Final attempt that stops the process
    success = reconnector.attempt_reconnect(init_callback)
    assert success is False

    # Should now log the critical failure
    reconnector.logger.critical.assert_called_once()


def test_reset_attempts(reconnector):
    """Test explicit reset of attempts."""
    reconnector.reconnect_attempts = 5
    reconnector.reset_attempts()
    assert reconnector.reconnect_attempts == 0
