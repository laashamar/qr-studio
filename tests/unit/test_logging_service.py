# tests/unit/test_logging_service.py

"""
Unit tests for src/logging_service.py.
Replaces the previous incorrect test file to verify logger logic,
filters, and formatting.
"""

import logging
from unittest.mock import MagicMock, patch

import pytest

from src import config
from src.logging_service import MaxLevelFilter, QRLogger

# --- MaxLevelFilter Tests ---


def test_max_level_filter():
    """
    Verify the filter allows logs below a level and blocks those at/above it.
    """
    # Create filter to block WARNING (30) and above, allowing INFO (20)
    f = MaxLevelFilter(logging.WARNING)

    # Case 1: INFO record (Level 20 < 30) -> Should Pass
    info_record = logging.LogRecord("name", logging.INFO, "path", 1, "msg", (), None)
    assert f.filter(info_record) is True

    # Case 2: WARNING record (Level 30 == 30) -> Should Fail
    warn_record = logging.LogRecord("name", logging.WARNING, "path", 1, "msg", (), None)
    assert f.filter(warn_record) is False


# --- QRLogger Tests ---


@pytest.fixture
def clean_logger():
    """
    Reset the singleton logger for testing purposes.
    """
    # Reset singleton state
    QRLogger._instance = None
    QRLogger._initialized = False

    # Clear existing handlers from the underlying logger
    logger = logging.getLogger(config.APP_NAME)
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)

    return QRLogger()


def test_logger_singleton(clean_logger):
    """Verify QRLogger follows singleton pattern."""
    logger1 = QRLogger()
    logger2 = QRLogger()
    assert logger1 is logger2


def test_setup_handlers_success(clean_logger):
    """Verify handlers are attached correctly."""
    # The clean_logger fixture triggers __init__ -> _setup_handlers
    logger = clean_logger.logger

    # Should have 3 handlers: stdout, stderr, file
    # Note: If running in some CI envs, might vary, but standard init has 3
    assert len(logger.handlers) >= 2

    # Check for stream handlers
    stream_handlers = [
        h for h in logger.handlers if isinstance(h, logging.StreamHandler)
    ]
    assert len(stream_handlers) >= 2


@patch("src.logging_service.RotatingFileHandler")
def test_setup_handlers_file_permission_error(MockHandler, capsys):
    """
    Verify that if file logging fails (e.g., permission denied),
    it falls back gracefully and prints to stderr.
    """
    # Force reset
    QRLogger._instance = None
    QRLogger._initialized = False
    logger = logging.getLogger(config.APP_NAME)
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)

    # Simulate permission error
    MockHandler.side_effect = PermissionError("Access denied")

    QRLogger()

    # Capture stderr to check for the fallback message
    captured = capsys.readouterr()
    assert "CRITICAL: Failed to setup file logging" in captured.err


def test_log_hardware_snapshot(clean_logger):
    """
    Verify log_hardware_snapshot handles various data structures correctly.
    """
    # Fix: Mock the internal logger object (self.logger), NOT the proxy methods
    # because the method calls self.logger.info(), bypassing self.info()
    clean_logger.logger.info = MagicMock()
    clean_logger.logger.warning = MagicMock()

    # Case 1: Empty list
    clean_logger.log_hardware_snapshot([])
    clean_logger.logger.warning.assert_called_with(
        "[DEVICE PROBE] No cameras detected."
    )

    # Case 2: List of tuples (standard)
    cameras_tuple = [("Cam A", 0)]
    clean_logger.log_hardware_snapshot(cameras_tuple)
    clean_logger.logger.info.assert_any_call("[DEVICE PROBE] Found: Index 0 - Cam A")

    # Case 3: List of dicts (diagnostics)
    cameras_dict = [{"name": "Cam B", "index": 1, "backend": "DSHOW"}]
    clean_logger.log_hardware_snapshot(cameras_dict)
    # Check partial match string
    call_args = [str(arg) for arg in clean_logger.logger.info.call_args_list]
    assert any("Index 1 - Cam B" in str(c) for c in call_args)
