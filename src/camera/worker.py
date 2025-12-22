# worker.py

"""Camera worker for frame capture and QR code detection.

Handles the main video capture loop by consuming frames from the robust
CameraStream. Delegates QR detection and visualization to the vision module.
Runs in a background thread via QThreadPool.
"""

import time
from typing import Optional

import cv2
import numpy as np
from PySide6.QtCore import Signal
from PySide6.QtGui import QImage

from src import config, vision
from src.camera.stream import CameraStream
from src.core import BaseWorkerSignals, SafeRunnable


class CameraWorkerSignals(BaseWorkerSignals):
    """Defines the signals available from the CameraWorker."""

    frame_captured = Signal(QImage)
    code_detected = Signal(str)


class CameraWorker(SafeRunnable):
    """Worker thread for handling camera capture and QR detection.

    Uses CameraStream for robust frame acquisition (reconnection, watchdog).
    Continuously polls the stream, detects QR codes, and emits signals.

    Threading Contract:
    - Call stop() to signal the loop to terminate.
    - Emits frame_captured for each processed frame.
    - Emits code_detected when QR code is found.
    - Emits finished when loop exits.
    """

    def __init__(self, camera_index=config.DEFAULT_CAMERA_INDEX):
        super().__init__()
        self.camera_index = camera_index
        self.signals = CameraWorkerSignals()
        self.is_running = True

        # Double Buffering State
        self._buffer_a: Optional[np.ndarray] = None
        self._buffer_b: Optional[np.ndarray] = None
        self._use_buffer_a = True

    def work(self):
        """Main capture loop.

        Initializes CameraStream, polls for frames, and delegates processing.
        Handles graceful shutdown and resource cleanup via CameraStream context.
        """
        # Initialize the robust stream wrapper
        stream = CameraStream(
            self.camera_index,
            width=config.CAMERA_DEFAULT_WIDTH,
            height=config.CAMERA_DEFAULT_HEIGHT,
        )

        if not stream.is_opened():
            raise RuntimeError(config.ERR_MSG_CAMERA_OPEN_FAILED)

        stream.start()

        try:
            while self.is_running:
                # Poll the stream for the latest frame (non-blocking)
                ret, frame = stream.read()

                if not ret:
                    # Stream might be initializing, reconnecting, or camera is dead.
                    # Sleep briefly to prevent busy-looping CPU usage.
                    time.sleep(0.02)
                    continue

                # --- 1. Analysis (Pure Logic) ---
                # Delegate detection to vision module
                data, bbox = vision.detect_qr(frame)

                if data:
                    self.signals.code_detected.emit(data)

                    # --- 2. Visualization (Pure Logic) ---
                    # Delegate drawing to vision module (returns a copy)
                    frame = vision.draw_bounding_box(frame, bbox)

                # --- 3. Transformation (Data Transfer) ---
                # Double Buffering Optimization to avoid new allocs + .copy()

                # Check dimensions
                h, w, ch = frame.shape

                # Initialize buffers if mismatched
                if self._buffer_a is None or self._buffer_a.shape != (h, w, 3):
                    # Pre-allocate two RGB buffers
                    self._buffer_a = np.zeros((h, w, 3), dtype=np.uint8)
                    self._buffer_b = np.zeros((h, w, 3), dtype=np.uint8)
                    self._use_buffer_a = True

                # Select target buffer
                target_buffer = self._buffer_a if self._use_buffer_a else self._buffer_b

                # Direct conversion into pre-allocated buffer
                # This avoids creating a new numpy array
                cv2.cvtColor(frame, cv2.COLOR_BGR2RGB, dst=target_buffer)

                # Create QImage WRAPPING the numpy buffer.
                # Crucially, we do NOT call .copy().
                # Safety: We swap buffers next frame, so this buffer stays valid
                # and untouched by the worker until we cycle back.
                # Format_RGB888 expects 3 bytes per pixel
                bytes_per_line = 3 * w
                qt_image = QImage(
                    target_buffer.data,
                    w,
                    h,
                    bytes_per_line,
                    QImage.Format.Format_RGB888,
                )

                # Toggle buffer for next iteration
                self._use_buffer_a = not self._use_buffer_a

                self.signals.frame_captured.emit(qt_image)

                # Optional: yield slightly to UI thread if needed, though QThreadPool
                # handles scheduling. A tiny sleep ensures we don't hog the GIL
                # if frames are coming in faster than UI renders.
                time.sleep(0.005)

        finally:
            # Ensure resources are released when the loop ends or crashes
            stream.stop()

    def stop(self):
        """Signals the loop to stop.

        Safe to call from any thread. The worker will exit gracefully
        on the next iteration.
        """
        self.is_running = False
