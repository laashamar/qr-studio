# src/logging_service.py
"""
Centralized logging configuration and service for the application.
"""

import logging
import platform
import sys
import threading
from datetime import datetime
from logging.handlers import RotatingFileHandler

from src import config


class MaxLevelFilter(logging.Filter):
    """Filter that only allows log records with a level STRICTLY
    LOWER than the specified maximum level (e.g., INFO when max_level is WARNING).
    """

    def __init__(self, max_level):
        super().__init__()
        self.max_level = max_level

    def filter(self, record):
        """Allow only records with level < max_level."""
        # Returnerer True for nivåer som er lavere enn det spesifiserte maksimumsnivået
        return record.levelno < self.max_level


class QRLogger:
    """Singleton logger class that handles thread-safe logging to both
    console (stdout/stderr) and a rotating file in the user data directory.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        """Create or return the singleton instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(QRLogger, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        # Ensure thread-safe initialization
        with QRLogger._lock:
            if self._initialized:
                return

            self.logger = logging.getLogger(config.APP_NAME)
            self.logger.setLevel(logging.DEBUG)
            self.logger.propagate = (
                False  # Prevent double logging if root logger is used
            )

            # Prevent adding handlers multiple times
            if not self.logger.handlers:
                self._setup_handlers()
                self._log_initialization_header()

            self._initialized = True

    def _setup_handlers(self):
        """Configures the stream (stdout/stderr) and file handlers."""
        # Standard formatter for console and file handlers
        console_formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(threadName)-15s | "
            "%(module)-15s | %(message)s"
        )

        # 1. Console Handler (sys.stdout) - For INFO og DEBUG (nivå < WARNING)
        # Bruker filter for å unngå duplisert logging av WARNING/ERROR/CRITICAL.
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setLevel(logging.DEBUG)  # Aksepterer alt
        # Filtrerer vekk WARNING+
        stdout_handler.addFilter(MaxLevelFilter(logging.WARNING))
        stdout_handler.setFormatter(console_formatter)
        self.logger.addHandler(stdout_handler)

        # 2. Error Handler (sys.stderr) - For WARNING og høyere (Umiddelbar utskrift)
        stderr_handler = logging.StreamHandler(sys.stderr)
        stderr_handler.setLevel(logging.WARNING)  # Aksepterer kun WARNING+
        stderr_handler.setFormatter(console_formatter)
        self.logger.addHandler(stderr_handler)

        # 3. File Handler (RotatingFileHandler) - Uendret, fortsatt DEBUG
        try:
            log_dir = config.LOG_DIR
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / config.LOG_FILENAME

            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=50 * 1024 * 1024,  # 50 MB
                backupCount=10,
                encoding="utf-8",
                delay=True,  # Delay creation until write
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(console_formatter)  # Gjenbruk formatter
            self.logger.addHandler(file_handler)

        except Exception as e:
            # Fallback til konsoll hvis fillogging feiler
            print(f"CRITICAL: Failed to setup file logging: {e}", file=sys.stderr)

    def _log_initialization_header(self):
        """Writes the system information header to the log."""
        header = (
            "\n"
            + "=" * 80
            + "\n"
            + f"[{config.APP_NAME} INITIALIZATION]\n"
            + f"Timestamp: {datetime.now().isoformat()}\n"
            + f"OS: {platform.system()} {platform.release()} ({platform.version()})\n"
            + f"Python: {sys.version.split()[0]} ({platform.architecture()[0]})\n"
            + f"Processor: {platform.processor()}\n"
            + "=" * 80
        )
        self.logger.info(header)

    def log_hardware_snapshot(self, cameras: list):
        """Logs the initial probe of available camera indices/backends.

        Args:
            cameras: List of tuples or dicts containing camera info.
        """
        self.logger.info("[DEVICE PROBE] Starting camera hardware probe...")
        if not cameras:
            self.logger.warning("[DEVICE PROBE] No cameras detected.")
            return

        for cam in cameras:
            # Handle both tuple (name, index) and dict formats if necessary
            # Assuming list of (name, index) from CameraDetectorWorker
            if isinstance(cam, tuple) and len(cam) >= 2:
                name, index = cam[0], cam[1]
                self.logger.info(f"[DEVICE PROBE] Found: Index {index} - {name}")
            elif isinstance(cam, dict):
                index = cam.get("index", "Unknown")
                name = cam.get("name", "Unknown")
                backend = cam.get("backend", "Unknown")
                self.logger.info(
                    f"[DEVICE PROBE] Found: Index {index} - {name} (Backend: {backend})"
                )
            else:
                self.logger.info(f"[DEVICE PROBE] Raw Info: {cam}")

        self.logger.info(f"[DEVICE PROBE] Total devices found: {len(cameras)}")

    # Proxy standard logging methods for convenience
    def debug(self, msg, *args, **kwargs):
        """Log a message with severity 'DEBUG'."""
        self.logger.debug(msg, *args, **kwargs)

    def info(self, msg, *args, **kwargs):
        """Log a message with severity 'INFO'."""
        self.logger.info(msg, *args, **kwargs)

    def warning(self, msg, *args, **kwargs):
        """Log a message with severity 'WARNING'."""
        self.logger.warning(msg, *args, **kwargs)

    def error(self, msg, *args, **kwargs):
        """Log a message with severity 'ERROR'."""
        self.logger.error(msg, *args, **kwargs)

    def critical(self, msg, *args, **kwargs):
        """Log a message with severity 'CRITICAL'."""
        self.logger.critical(msg, *args, **kwargs)
