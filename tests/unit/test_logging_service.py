# tests/unit/test_logging_service.py

import threading
from unittest.mock import patch

import pytest

from src.logging_service import QRLogger


@pytest.fixture
def reset_singleton():
    """Reset the singleton instance before each test."""
    QRLogger._instance = None
    yield
    QRLogger._instance = None


def test_singleton_pattern(reset_singleton):
    """Test that QRLogger follows the Singleton pattern."""
    logger1 = QRLogger()
    logger2 = QRLogger()
    assert logger1 is logger2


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


@patch("src.logging_service.RotatingFileHandler")
@patch("src.logging_service.config.LOG_DIR")
def test_handlers_setup(mock_log_dir, mock_handler, reset_singleton):
    """Test that handlers are set up correctly and only once."""
    # Mock the Path object behavior
    mock_log_dir.mkdir.return_value = None
    mock_log_dir.__truediv__.return_value = "dummy_log_file"

    # First initialization
    logger = QRLogger()

    # Verify handlers added
    assert len(logger.logger.handlers) >= 2  # Console + File

    # Second initialization shouldn't add more handlers
    logger2 = QRLogger()
    assert len(logger2.logger.handlers) == len(logger.logger.handlers)
