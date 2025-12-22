# src/camera/watchdog.py
"""Monitors the time between successful frame grabs to detect a stalled stream."""

import time

from src import config
from src.logging_service import QRLogger


class Watchdog:
    """Tracks the last successful frame time and logs warnings if the stream stalls.
    The primary responsibility is time tracking and warning, not stream recovery.
    """

    def __init__(self, logger: QRLogger):
        """Initializes the watchdog.

        Args:
            logger: The shared application logger instance.
        """
        self.logger = logger
        self.logger = logger
        self.timeout_s = config.WATCHDOG_TIMEOUT_S
        self.last_frame_time = time.time()
        self.last_frame_time = time.time()

    def reset_timer(self) -> None:
        """Sets the last successful frame time to the current time."""
        self.last_frame_time = time.time()

    def check_and_warn(self, camera_src_id: int) -> None:
        """Checks if the stream has stalled beyond the timeout and logs a warning.

        Args:
            camera_src_id: The ID of the camera being monitored (for logging).
        """
        current_time = time.time()
        elapsed_time = current_time - self.last_frame_time

        if elapsed_time > self.timeout_s:
            self.logger.warning(
                f"Watchdog: Camera {camera_src_id} stream stalled for "
                f"{elapsed_time:.2f}s (Timeout: {self.timeout_s:.2f}s)"
            )
            # Prevent excessive warning logs until another full timeout occurs
            # We set the timer forward just enough to reset the trigger condition.
            self.last_frame_time = (
                current_time - self.timeout_s + config.WATCHDOG_GRACE_PERIOD_S
            )
