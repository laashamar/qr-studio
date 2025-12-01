# tests/unit/test_logging_service.py

import threading
from unittest.mock import patch

import pytest

from src.logging_service import QRLogger


# Anchor: logging-reset-singleton
@pytest.fixture
def reset_singleton():
    """Reset the singleton instance and clear handlers before each test."""
    QRLogger._instance = None

    # Clear existing handlers from the underlying logger
    # to ensure _setup_handlers is called again
    import logging

    from src import config

    logger = logging.getLogger(config.APP_NAME)
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)

    yield
    QRLogger._instance = None
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)


# Anchor: logging-singleton
def test_singleton_pattern(reset_singleton):
    """Test that QRLogger follows the Singleton pattern."""
    logger1 = QRLogger()
    logger2 = QRLogger()
    assert logger1 is logger2


# Anchor: logging-thread-safety
def test_thread_safety(reset_singleton):
    """Test that concurrent initialization returns the same instance."""
    loggers = []

    def get_logger():
        loggers.append(QRLogger())

    threads = [threading.Thread(target=get_logger) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify all instances are identical
    first_logger = loggers[0]
    for logger in loggers[1:]:
        assert logger is first_logger


# Anchor: logging-handlers-setup
@patch("src.logging_service.RotatingFileHandler")
@patch("src.logging_service.config.LOG_DIR")
def test_handlers_setup(mock_log_dir, mock_handler, reset_singleton):
    """Test that handlers are set up correctly and only once."""
    # Mock the Path object behavior
    mock_log_dir.mkdir.return_value = None
    mock_log_dir.__truediv__.return_value = "dummy_log_file"

    # Ensure mocked handler has a valid level for logging comparisons
    import logging

    mock_handler.return_value.level = logging.DEBUG

    # First initialization
    logger = QRLogger()

    # Verify handlers added
    assert len(logger.logger.handlers) >= 2  # Console + File

    # Second initialization shouldn't add more handlers
    logger2 = QRLogger()
    assert len(logger2.logger.handlers) == len(logger.logger.handlers)


# Anchor: logging-handlers-setup-error
@patch("src.logging_service.RotatingFileHandler")
@patch("src.logging_service.config.LOG_DIR")
def test_handlers_setup_error(mock_log_dir, mock_handler, reset_singleton, capsys):
    """Test fallback when file handler setup fails."""
    # Simulate an error during file handler setup
    mock_log_dir.mkdir.side_effect = PermissionError("Access denied")

    logger = QRLogger()

    # Verify error was printed to stderr
    captured = capsys.readouterr()
    assert "CRITICAL: Failed to setup file logging" in captured.err
    # Should still have console handler
    assert len(logger.logger.handlers) >= 1


# Anchor: logging-hardware-snapshot
def test_log_hardware_snapshot(reset_singleton):
    """Test logging of hardware snapshot."""
    logger = QRLogger()
    with patch.object(logger, "logger") as mock_logger:
        # Test empty list
        logger.log_hardware_snapshot([])
        mock_logger.warning.assert_called_with("[DEVICE PROBE] No cameras detected.")

        # Test list of tuples
        cameras_tuples = [("Cam1", 0), ("Cam2", 1)]
        logger.log_hardware_snapshot(cameras_tuples)
        mock_logger.info.assert_any_call("[DEVICE PROBE] Found: Index 0 - Cam1")
        mock_logger.info.assert_any_call("[DEVICE PROBE] Found: Index 1 - Cam2")

        # Test list of dicts
        cameras_dicts = [
            {"name": "Cam3", "index": 2, "backend": "DSHOW"},
            {"name": "Cam4", "index": 3},  # Missing backend
        ]
        logger.log_hardware_snapshot(cameras_dicts)
        mock_logger.info.assert_any_call(
            "[DEVICE PROBE] Found: Index 2 - Cam3 (Backend: DSHOW)"
        )
        mock_logger.info.assert_any_call(
            "[DEVICE PROBE] Found: Index 3 - Cam4 (Backend: Unknown)"
        )

        # Test unknown format
        logger.log_hardware_snapshot(["invalid_format"])
        mock_logger.info.assert_any_call("[DEVICE PROBE] Raw Info: invalid_format")


# Anchor: logging-proxy-methods
def test_proxy_methods(reset_singleton):
    """Test that proxy methods call the underlying logger."""
    logger = QRLogger()
    with patch.object(logger, "logger") as mock_logger:
        logger.debug("debug msg")
        mock_logger.debug.assert_called_with("debug msg")

        logger.info("info msg")
        mock_logger.info.assert_called_with("info msg")

        logger.warning("warning msg")
        mock_logger.warning.assert_called_with("warning msg")

        logger.error("error msg")
        mock_logger.error.assert_called_with("error msg")

        logger.critical("critical msg")
        mock_logger.critical.assert_called_with("critical msg")
