# src/camera/stream.py
"""
Threaded Camera Stream for non-blocking video I/O.
Orchestrates reconnection, watchdog, and FPS monitoring logic.
"""

import sys
import threading
import typing as t

import cv2
import numpy as np

from src import config
from src.camera.fps_monitor import FpsMonitor
from src.camera.reconnection import Reconnector
from src.camera.watchdog import Watchdog
from src.logging_service import QRLogger

# Shared module-level logger to prevent per-instance handler allocation
_MODULE_LOGGER = QRLogger()


class CameraStream:
    """
    Handles threaded video capturing, decoupling frame reading from processing.

    Implements resilience features: automatic reconnection (Reconnector),
    stream stalling detection (Watchdog), and performance logging (FpsMonitor).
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
        self.logger = _MODULE_LOGGER

        # --- Sub-Module Initialization ---
        self.reconnector = Reconnector(self.logger, self.src)
        self.watchdog = Watchdog(self.logger)
        self.fps_monitor = FpsMonitor(self.logger, self.src)

        # --- Internal State ---
        self.stream: t.Optional[cv2.VideoCapture] = None
        self._initialize_stream()

        # Frame Buffer
        self.grabbed: bool = False
        self.frame: t.Optional[np.ndarray] = None

        if self._is_stream_open():
            # Prime the initial frame buffer
            self.grabbed, self.frame = self.stream.read()

        # Threading Control
        self.stopped: bool = False
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self.update, args=(), daemon=True)

    def _initialize_stream(self) -> bool:
        """
        Initializes the video capture stream. Returns True if opened successfully.
        """
        if self.stream is not None and self.stream.isOpened():
            self.stream.release()

        # Force DirectShow on Windows for better hot-plug performance
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        self.stream = cv2.VideoCapture(self.src, backend)

        if not self._is_stream_open():
            return False

        # Set resolution (critical for DSHOW to avoid default low-res)
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

        return True

    def _is_stream_open(self) -> bool:
        """Helper to check if the internal stream is open."""
        return self.stream is not None and self.stream.isOpened()

    def start(self) -> "CameraStream":
        """Starts the thread to read frames from the video stream."""
        if self._is_stream_open():
            self.thread.start()
        return self

    def update(self):
        """
        Thread loop: continuously reads the next available frame, orchestrated
        by dedicated sub-modules for monitoring and resilience.
        """
        empty_frame_count = 0

        try:
            while not self.stopped:
                # 1. Reconnection Check
                if not self._is_stream_open():
                    # Pass the initialization method to the reconnector handler
                    if not self.reconnector.attempt_reconnect(self._initialize_stream):
                        self.stopped = True
                        break
                    continue

                # 2. Watchdog Check (warns if previous frame took too long)
                self.watchdog.check_and_warn(self.src)

                try:
                    grabbed, frame = self.stream.read()
                except Exception as e:
                    self.logger.error(f"Error reading frame: {e}")
                    grabbed = False
                    frame = None

                if grabbed:
                    # 3. Successful Frame Handling
                    with self.lock:
                        self.grabbed = grabbed
                        self.frame = frame

                    # Reset state/timers in helper classes
                    self.watchdog.reset_timer()
                    self.reconnector.reset_attempts()
                    self.fps_monitor.tick()

                    empty_frame_count = 0
                else:
                    # 4. Failed Frame Handling (no frame grabbed)
                    empty_frame_count += 1
                    if empty_frame_count > config.MAX_EMPTY_FRAMES:
                        self.logger.warning(
                            f"Camera {self.src} consecutive empty frames: "
                            f"{empty_frame_count}. Initiating stream reset."
                        )
                        # Trigger recovery sequence by releasing stream
                        # and forcing reconnection
                        self._safe_release()
                        empty_frame_count = 0  # Reset counter
                        continue  # Jump to the start of the while loop for stream check

                # 5. FPS Logging
                self.fps_monitor.log_if_interval_passed()

        except Exception as e:
            self.logger.critical(f"CameraStream {self.src} thread crashed: {e}")
            import traceback

            self.logger.debug(traceback.format_exc())
        finally:
            # Ensure stream is released when thread exits
            self._safe_release()

    def _safe_release(self):
        """Thread-safe release of the camera stream."""
        with self.lock:
            if self.stream and self.stream.isOpened():
                self.stream.release()
            # Clear the stream reference to break circular references
            self.stream = None

    def read(self) -> t.Tuple[bool, t.Optional[np.ndarray]]:
        """Returns the most recent frame thread-safely."""
        with self.lock:
            return self.grabbed, self.frame

    def stop(
        self,
        join_timeout: float = config.CAMERA_THREAD_JOIN_TIMEOUT_S,
        aggressive: bool = False,
    ):
        """Stops the thread and releases resources deterministically.

        Args:
            join_timeout: Seconds to wait for thread join before warning.
            aggressive: If True, perform multi-pass garbage collection and
                clear all remaining instance attributes to accelerate memory
                release in tight test loops. Use only in tests or shutdown.
        """
        import gc

        self.logger.debug(f"Stopping CameraStream {self.src} thread...")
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

        if self.thread and self.thread.is_alive():
            self.logger.warning(f"CameraStream {self.src} thread failed to join.")

        # Clear frame buffer under lock
        with self.lock:
            self.frame = None
            self.grabbed = False

        # Clear all references to allow GC
        self.thread = None
        self.stream = None

        # Break circular references in helper modules
        # These may hold references to logger/callbacks
        self.reconnector = None
        self.watchdog = None
        self.fps_monitor = None
        self.logger = None
        self.lock = None

        # Force immediate garbage collection for memory leak tests
        gc.collect()
        if aggressive:
            # Additional passes can help collect lingering cycle participants
            gc.collect()
            gc.collect()
            # As a last resort, clear any remaining attributes to break hidden refs
            for attr in list(vars(self).keys()):
                # Skip already cleared items and builtins
                if getattr(self, attr) is not None:
                    try:
                        setattr(self, attr, None)
                    except Exception:
                        pass

    def is_opened(self) -> bool:
        """Returns the current status of the internal stream."""
        return self._is_stream_open()
