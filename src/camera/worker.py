"""
Camera worker for frame capture and QR code detection.

Handles the main video capture loop, delegating QR detection and visualization
to the vision module. Runs in a background thread to avoid blocking the UI.
"""

import cv2
from PySide6.QtCore import Signal
from PySide6.QtGui import QImage

from src import config, vision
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

    Runs in a background thread to avoid blocking the UI. Continuously captures
    frames, detects QR codes, and emits signals for UI updates.

    Threading Contract:
    - Call stop() to signal the loop to terminate
    - Emits frame_captured for each processed frame
    - Emits code_detected when QR code is found
    - Emits finished when loop exits
    - Emits error if camera fails to open
    """

    def __init__(self, camera_index=config.DEFAULT_CAMERA_INDEX):
        super().__init__()
        self.camera_index = camera_index
        self.signals = CameraWorkerSignals()
        self.is_running = True

    def work(self):
        """
        Main capture loop.

        Delegates analysis and visualization to the vision module.
        Converts frames from BGR (OpenCV) to RGB (Qt) for display.
        """
        cap = cv2.VideoCapture(self.camera_index)

        if not cap.isOpened():
            raise Exception("Could not open camera: Camera index 0 unavailable")

        try:
            while self.is_running:
                ret, frame = cap.read()
                if not ret:
                    break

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
                qt_image = QImage(
                    rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888
                )

                # Copy the image to ensure data ownership is transferred safely
                # (QImage from buffer shares memory by default)
                self.signals.frame_captured.emit(qt_image.copy())

        finally:
            cap.release()

    def stop(self):
        """
        Signals the loop to stop.

        Safe to call from any thread. The worker will exit gracefully
        on the next iteration.
        """
        self.is_running = False
