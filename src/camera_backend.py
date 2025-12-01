# src/camera_backend.py

"""
Backend module for camera handling.
Provides a thread-safe CameraStream class for non-blocking I/O.
"""

import sys
import threading
import time

import cv2

from src import config
from src.logging_service import QRLogger


class CameraStream:
    """
    Handles threaded video capturing to prevent I/O blocking.
    On Windows, forces cv2.CAP_DSHOW for faster initialization.
    """

    def __init__(
        self,
        src: int,
        width: int = config.CAMERA_DEFAULT_WIDTH,
        height: int = config.CAMERA_DEFAULT_HEIGHT,
    ):
        self.src = src
        self.width = width
        self.height = height
        self.logger = QRLogger()

        self.stream = None
        self._initialize_stream()

        self.grabbed = False
        self.frame = None
        if self.stream.isOpened():
            self.grabbed, self.frame = self.stream.read()

        self.stopped = False
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self.update, args=(), daemon=True)

    def _initialize_stream(self):
        """Initializes the video capture stream."""
        # Force DirectShow on Windows for better hot-plug performance
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        self.stream = cv2.VideoCapture(self.src, backend)

        # Set resolution (critical for DSHOW to avoid default low-res)
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

    def start(self):
        """Starts the thread to read frames from the video stream."""
        if self.stream.isOpened():
            self.thread.start()
        return self

    def update(self):
        """Thread loop: continuously reads the next available frame."""
        last_frame_time = time.time()
        empty_frame_count = 0
        reconnect_attempts = 0
        frames_processed = 0
        last_fps_log_time = time.time()

        while not self.stopped:
            # Auto-reconnection logic if stream is closed or failed
            if not self.stream.isOpened():
                if reconnect_attempts < config.MAX_RECONNECT_ATTEMPTS:
                    reconnect_attempts += 1
                    self.logger.error(
                        f"Connection lost. Attempting reconnection "
                        f"(Attempt {reconnect_attempts}/"
                        f"{config.MAX_RECONNECT_ATTEMPTS})..."
                    )
                    time.sleep(config.RECONNECT_DELAY_MS / 1000.0)
                    self._initialize_stream()
                    continue
                else:
                    self.logger.critical(
                        f"Failed to reconnect to camera {self.src} after "
                        f"{config.MAX_RECONNECT_ATTEMPTS} attempts."
                    )
                    self.stopped = True
                    break

            try:
                grabbed, frame = self.stream.read()
            except Exception as e:
                self.logger.error(f"Error reading frame: {e}")
                grabbed = False
                frame = None

            # Watchdog: Check time since last valid frame
            current_time = time.time()
            if current_time - last_frame_time > (config.WATCHDOG_TIMEOUT_MS / 1000.0):
                self.logger.warning(
                    f"Watchdog: Stream stalled for "
                    f"{current_time - last_frame_time:.2f}s"
                )
                # We don't force reconnect here yet, just warn as per spec

            if grabbed:
                with self.lock:
                    self.grabbed = grabbed
                    self.frame = frame

                last_frame_time = current_time
                empty_frame_count = 0
                reconnect_attempts = 0  # Reset on success
                frames_processed += 1
            else:
                empty_frame_count += 1
                if empty_frame_count > config.MAX_EMPTY_FRAMES:
                    self.logger.warning(
                        f"Consecutive empty frames: {empty_frame_count}"
                    )
                    # Reset counter to avoid spamming warning immediately after recovery
                    empty_frame_count = 0

                # Trigger recovery sequence
                self._safe_release()
                continue

            # FPS Logging
            if current_time - last_fps_log_time > config.FPS_LOG_INTERVAL_S:
                fps = frames_processed / (current_time - last_fps_log_time)
                self.logger.info(f"Camera {self.src} FPS: {fps:.2f}")
                frames_processed = 0
                last_fps_log_time = current_time

        # Ensure stream is released when thread exits
        self._safe_release()

    def _safe_release(self):
        """Thread-safe release of the camera stream."""
        with self.lock:
            if self.stream and self.stream.isOpened():
                self.stream.release()

    def read(self):
        """Returns the most recent frame thread-safely."""
        with self.lock:
            return self.grabbed, self.frame

    def stop(self, join_timeout: float = 2.0):
        """Stops the thread and releases resources deterministically."""
        import gc

        # Signal thread to stop
        self.stopped = True

        # Release capture to signal any blocking read to return
        try:
            if self.stream:
                self.stream.release()
        except (cv2.error, Exception):
            # OpenCV error during release - stream may already be released
            pass

        # Join the thread with timeout
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=join_timeout)

        # Clear thread reference to allow GC
        self.thread = None

        # Clear stream reference to allow GC
        self.stream = None

        # Explicitly clear the frame buffer to free memory
        with self.lock:
            self.frame = None
            self.grabbed = False

        # Help garbage collector in tests
        gc.collect()

    def is_opened(self) -> bool:
        return self.stream is not None and self.stream.isOpened()
