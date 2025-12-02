# src/camera/stream.py
"""
Threaded Camera Stream for non-blocking video I/O.
Orchestrates reconnection, watchdog, and FPS monitoring logic.
"""

import gc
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

# Module-level shared logger to avoid per-instance handler allocation
_module_logger = QRLogger()


# Use one shared logger instance for all CameraStream objects to avoid
# repeatedly creating logger state/handlers which can accumulate memory
# in long-running loops or tests that create many streams.
_MODULE_LOGGER = QRLogger()


class CameraStream:
    """
    Handles threaded video capturing, decoupling frame reading from processing.

    Implements resilience features: automatic reconnection (Reconnector),
    stream stalling detection (Watchdog), and performance logging (FpsMonitor).
    """

    def __init__(self,
        self,
        src: int,
        width: int = config.CAMERA_DEFAULT_WIDTH,
        height: int = config.CAMERA_DEFAULT_HEIGHT,
    ):
        self.src = src
        self.width = width
        self.height = height
        # Use module-level shared logger to avoid per-instance handler allocation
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
                try:
                    self.stream.release()
                except Exception:
                    # Ignore errors during release; best-effort
                    pass
            # Break the strong reference under the lock so other threads
            # cannot reacquire it and keep it alive.
            self.stream = None

    def read(self) -> t.Tuple[bool, t.Optional[np.ndarray]]:
        """Returns the most recent frame thread-safely."""
        with self.lock:
            return self.grabbed, self.frame

    def stop(self, join_timeout: float = config.CAMERA_THREAD_JOIN_TIMEOUT_S):
        """Stops the thread and releases resources deterministically."""
        import gc

        self.logger.debug(f"Stopping CameraStream {self.src} thread...")
        # Signal thread to stop
        self.stopped = True

        # Release capture to signal any blocking read to return
        try:
            if self.stream:
                try:
                    self.stream.release()
                except (cv2.error, Exception):
                    # OpenCV error during release - stream may already be released
                    pass
        except Exception:
            # Defensive: if stream attribute access fails
            pass

        # Join the thread with timeout
        if self.thread is not None and getattr(self.thread, "is_alive", lambda: False)():
            try:
                self.thread.join(timeout=join_timeout)
            except Exception:
                pass

        if self.thread and getattr(self.thread, "is_alive", lambda: False)():
            try:
                self.logger.warning(f"CameraStream {self.src} thread failed to join.")
            except Exception:
                pass

        # Clear thread reference to allow GC
        self.thread = None

        # Explicitly clear the frame buffer to free memory
        try:
            with self.lock:
                self.frame = None
                self.grabbed = False
        except Exception:
            # If lock is already gone, ignore
            pass

        # Clear stream reference as well (defensive)
        self.stream = None

        # Clear references to helper objects so they can be GC'd deterministically
        self.reconnector = None
        self.watchdog = None
        self.fps_monitor = None

        # Do not clear shared module logger; only drop the instance reference
        # so per-instance references do not prevent GC of other attributes.
        try:
            self.logger = None
        except Exception:
            pass

        # Optionally clear the lock reference
        try:
            self.lock = None
        except Exception:
            pass

        # Help garbage collector in tests
        gc.collect()

    def is_opened(self) -> bool:
        """Returns the current status of the internal stream."""
        return self._is_stream_open()