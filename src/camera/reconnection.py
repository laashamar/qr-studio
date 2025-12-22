# src/camera/reconnection.py
"""Handles automatic camera reconnection attempts and persistence."""

import time
from typing import Callable

from src import config
from src.logging_service import QRLogger


class Reconnector:
    """Manages reconnection attempts when a camera stream is lost.
    Focused on tracking attempts and applying delays.
    """

    def __init__(self, logger: QRLogger, camera_src_id: int):
        """Initializes the reconnection manager.

        Args:
            logger: The shared application logger instance.
            camera_src_id: The ID of the camera being managed (for logging).
        """
        self.logger = logger
        self.src_id = camera_src_id
        self.max_attempts = config.MAX_RECONNECT_ATTEMPTS
        self.src_id = camera_src_id
        self.max_attempts = config.MAX_RECONNECT_ATTEMPTS
        self.delay_s = config.RECONNECT_DELAY_S
        self.reconnect_attempts = 0
        self.reconnect_attempts = 0

    def attempt_reconnect(self, init_stream_callback: Callable[[], bool]) -> bool:
        """Attempts to reconnect the camera up to a maximum number of times.

        Args:
            init_stream_callback: A callable function (e.g., self._initialize_stream)
                                  that attempts to re-open the camera and returns
                                  True if successful, False otherwise.

        Returns:
            True if reconnection was successful, False otherwise (indicating stop).
        """
        if self.reconnect_attempts < self.max_attempts:
            self.reconnect_attempts += 1
            self.logger.error(
                f"Camera {self.src_id} connection lost. Attempting reconnection "
                f"(Attempt {self.reconnect_attempts}/{self.max_attempts})..."
            )
            time.sleep(self.delay_s)

            if init_stream_callback():
                self.logger.info(f"Camera {self.src_id} successfully reconnected.")
                self.reconnect_attempts = 0
                return True
            else:
                return False  # Failed attempt, will retry in next loop iteration
        else:
            self.logger.critical(
                f"Failed to reconnect to camera {self.src_id} after "
                f"{self.max_attempts} attempts. Stopping thread."
            )
            return False

    def reset_attempts(self) -> None:
        """Resets the reconnection attempt counter on successful operation."""
        self.reconnect_attempts = 0
