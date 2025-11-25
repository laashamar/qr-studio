# src/reader.py

"""
Reader Module for QR Studio.
Handles camera access, video streaming, and QR code detection.
"""

import sys
import traceback

import cv2
from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal, Slot
from PySide6.QtGui import QGuiApplication, QImage, QPixmap
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class CameraWorkerSignals(QObject):
    """
    Defines the signals available from the CameraWorker.
    """

    frame_captured = Signal(QImage)
    code_detected = Signal(str)
    finished = Signal()
    error = Signal(tuple)


class CameraWorker(QRunnable):
    """
    Worker thread for handling camera capture and QR detection.
    Runs in a background thread to avoid blocking the UI.
    """

    def __init__(self, camera_index=0):
        super().__init__()
        self.camera_index = camera_index
        self.signals = CameraWorkerSignals()
        self.is_running = True

    @Slot()
    def run(self):
        """
        Main capture loop.
        """
        cap = cv2.VideoCapture(self.camera_index)
        detector = cv2.QRCodeDetector()

        if not cap.isOpened():
            self.signals.error.emit(
                (Exception, "Could not open camera", "Camera index 0 unavailable")
            )
            self.signals.finished.emit()
            return

        try:
            while self.is_running:
                ret, frame = cap.read()
                if not ret:
                    break

                # Detect and Decode QR
                data, bbox, _ = detector.detectAndDecode(frame)

                if data:
                    self.signals.code_detected.emit(data)
                    # Draw bounding box if detected
                    if bbox is not None:
                        # bbox is a list of points, need to convert to int for polylines
                        points = bbox.astype(int)
                        cv2.polylines(
                            frame,
                            [points],
                            isClosed=True,
                            color=(0, 255, 0),
                            thickness=3,
                        )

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

        except Exception:
            exctype, value = sys.exc_info()[:2]
            self.signals.error.emit((exctype, value, traceback.format_exc()))
        finally:
            cap.release()
            self.signals.finished.emit()

    def stop(self):
        """
        Signals the loop to stop.
        """
        self.is_running = False


class ReaderTab(QWidget):
    """
    UI for the QR Reader.
    Displays the camera feed and detected QR content.
    """

    def __init__(self):
        super().__init__()
        self.threadpool = QThreadPool()
        self.camera_worker = None
        self.init_ui()

    def init_ui(self):
        """Setup the user interface layout."""
        main_layout = QHBoxLayout(self)

        # --- Left Column: Camera Feed ---
        feed_panel = QGroupBox("Camera Feed")
        feed_layout = QVBoxLayout(feed_panel)

        self.lbl_feed = QLabel("Camera Off")
        self.lbl_feed.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_feed.setStyleSheet(
            "background-color: #000; color: #fff; border: 1px solid #333;"
        )
        self.lbl_feed.setMinimumSize(400, 300)
        # Set a scaling policy to allow resizing but keep aspect ratio
        self.lbl_feed.setScaledContents(True)

        feed_layout.addWidget(self.lbl_feed)

        # Controls under the feed
        controls_layout = QHBoxLayout()
        self.btn_start = QPushButton("Start Camera")
        self.btn_start.clicked.connect(self.start_camera)

        self.btn_stop = QPushButton("Stop Camera")
        self.btn_stop.clicked.connect(self.stop_camera)
        self.btn_stop.setEnabled(False)

        controls_layout.addWidget(self.btn_start)
        controls_layout.addWidget(self.btn_stop)
        feed_layout.addLayout(controls_layout)

        main_layout.addWidget(feed_panel, stretch=2)

        # --- Right Column: Results ---
        result_panel = QGroupBox("Detected Content")
        result_layout = QVBoxLayout(result_panel)

        self.txt_result = QTextEdit()
        self.txt_result.setReadOnly(True)
        self.txt_result.setPlaceholderText("Scan a QR code to see content here...")
        result_layout.addWidget(self.txt_result)

        self.btn_copy = QPushButton("Copy to Clipboard")
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        self.btn_copy.setEnabled(False)
        result_layout.addWidget(self.btn_copy)

        main_layout.addWidget(result_panel, stretch=1)

    @Slot()
    def start_camera(self):
        """Starts the camera worker."""
        if self.camera_worker is not None:
            return

        self.camera_worker = CameraWorker()
        self.camera_worker.signals.frame_captured.connect(self.update_feed)
        self.camera_worker.signals.code_detected.connect(self.handle_detection)
        self.camera_worker.signals.error.connect(self.handle_error)
        self.camera_worker.signals.finished.connect(self.on_camera_stopped)

        self.threadpool.start(self.camera_worker)

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.lbl_feed.setText("Starting Camera...")

    @Slot()
    def stop_camera(self):
        """Stops the camera worker."""
        if self.camera_worker:
            self.camera_worker.stop()
            # The finished signal will handle UI reset
            self.camera_worker = None

    @Slot(QImage)
    def update_feed(self, image):
        """Updates the video feed label with the new frame."""
        pixmap = QPixmap.fromImage(image)

        # Scale to fit the label while maintaining aspect ratio
        # Note: setScaledContents(True) on QLabel handles simple scaling,
        # but for better quality/control we can do it here if needed.
        # For now, we rely on the QLabel's scaling or just set the pixmap.
        # If the label size is dynamic, setScaledContents(True) is easier.

        self.lbl_feed.setPixmap(pixmap)

    @Slot(str)
    def handle_detection(self, code):
        """Handles a detected QR code."""
        if self.txt_result.toPlainText() != code:
            self.txt_result.setText(code)
            self.btn_copy.setEnabled(True)

    @Slot(tuple)
    def handle_error(self, error_info):
        """Handles errors from the worker."""
        _, value, _ = error_info
        QMessageBox.critical(self, "Camera Error", str(value))
        self.stop_camera()

    @Slot()
    def on_camera_stopped(self):
        """Resets UI when camera stops."""
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.lbl_feed.clear()
        self.lbl_feed.setText("Camera Off")

    @Slot()
    def copy_to_clipboard(self):
        """Copies the result text to clipboard."""
        clipboard = QGuiApplication.clipboard()
        clipboard.setText(self.txt_result.toPlainText())

    def closeEvent(self, event):
        """Ensure camera is stopped when closing the tab/window."""
        self.stop_camera()
        super().closeEvent(event)
