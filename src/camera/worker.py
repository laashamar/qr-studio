# worker.py

"""
Camera worker for frame capture and QR code detection.

Handles the main video capture loop by consuming frames from the robust
CameraStream. Delegates QR detection and visualization to the vision module.
Runs in a background thread via QThreadPool.
"""

import time

import cv2
from PySide6.QtCore import Signal
from PySide6.QtGui import QImage

from src import config, vision
from src.camera.stream import CameraStream
from src.core import BaseWorkerSignals, SafeRunnable


class CameraWorkerSignals(BaseWorkerSignals):
    """
    Defines the signals available from the CameraWorker.
    """

    frame_captured = Signal(QImage)
    code_detected = Signal(str)


class CameraWorker(SafeRunnable):
    """
    Worker thread for handling camera capture and QR detection.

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

    def work(self):
        """
        Main capture loop.

        Initializes CameraStream, polls for frames, and delegates processing.
        Handles graceful shutdown and resource cleanup via CameraStream context.
        """
        # Initialize the robust stream wrapper
        stream = CameraStream(
            self.camera_index,
            width=config.CAMERA_DEFAULT_WIDTH,
            height=config.CAMERA_DEFAULT_HEIGHT,
        )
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
                # Convert Frame BGR (OpenCV) -> RGB (Qt)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_frame.shape
                bytes_per_line = ch * w

                # Create QImage from data
                # copy() is essential because rgb_frame.data is pointer to local memory
                qt_image = QImage(
                    rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888
                ).copy()

                self.signals.frame_captured.emit(qt_image)

                # Optional: yield slightly to UI thread if needed, though QThreadPool
                # handles scheduling. A tiny sleep ensures we don't hog the GIL
                # if frames are coming in faster than UI renders.
                time.sleep(0.005)

        finally:
            # Ensure resources are released when the loop ends or crashes
            stream.stop()

    def stop(self):
        """
        Signals the loop to stop.

        Safe to call from any thread. The worker will exit gracefully
        on the next iteration.
        """
        self.is_running = False
