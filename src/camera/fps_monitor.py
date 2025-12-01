# src/camera/fps_monitor.py
"""
Calculates and logs the Frames Per Second (FPS) of the camera stream.
"""

import time

from src import config
from src.logging_service import QRLogger


class FpsMonitor:
    """
    Calculates and logs the FPS over a defined interval.
    """

    def __init__(self, logger: QRLogger, camera_src_id: int):
        """
        Initializes the FPS monitor.

        Args:
            logger: The shared application logger instance.
            camera_src_id: The ID of the camera being monitored (for logging).
        """
        self.logger = logger
        self.src_id = camera_src_id
        self.log_interval_s = config.FPS_LOG_INTERVAL_S
        self.frames_processed = 0
        self.last_log_time = time.time()

    def tick(self) -> None:
        """Increments the frame counter."""
        self.frames_processed += 1

    def log_if_interval_passed(self) -> None:
        """
        Calculates and logs the FPS if the logging interval has elapsed.
        Resets the counters and timer on log.
        """
        current_time = time.time()
        elapsed_time = current_time - self.last_log_time

        if elapsed_time >= self.log_interval_s:
            # Avoid ZeroDivisionError, though elapsed_time should be > 0 here
            if elapsed_time > 0:
                fps = self.frames_processed / elapsed_time
                self.logger.info(
                    f"Camera {self.src_id} FPS: {fps:.2f} "
                    f"(Processed: {self.frames_processed} frames)"
                )

            # Reset counters and timer
            self.frames_processed = 0
            self.last_log_time = current_time
