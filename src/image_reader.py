# src/image_reader.py

"""
Image Reader Module for QR Studio.
Handles loading static images and detecting QR codes within them.
"""

import cv2
from PySide6.QtCore import Qt, QThreadPool, Slot
from PySide6.QtGui import QGuiApplication, QImage, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src import config, styles
from src.workers import ImageProcessingWorker


class ImageReaderTab(QWidget):
    """
    UI for the Image Reader.
    Allows users to load an image file and attempts to decode a QR code.
    """

    def __init__(self):
        super().__init__()
        self.threadpool = QThreadPool()
        self.init_ui()

    def init_ui(self):
        """Setup the user interface layout."""
        main_layout = QHBoxLayout(self)

        # --- Left Column: Controls ---
        control_panel = QGroupBox("Controls")
        control_layout = QVBoxLayout(control_panel)
        control_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.btn_open = QPushButton("Open Image File")
        self.btn_open.clicked.connect(self.open_file)
        self.btn_open.setStyleSheet(styles.BUTTON_CSS)
        control_layout.addWidget(self.btn_open)

        # Add stretch to push buttons up
        control_layout.addStretch()

        main_layout.addWidget(control_panel, stretch=1)

        # --- Right Column: Preview & Results ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        # Preview Group
        preview_group = QGroupBox("Image Preview")
        preview_layout = QVBoxLayout(preview_group)

        self.lbl_preview = QLabel("No image loaded")
        self.lbl_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview.setStyleSheet(
            f"background-color: {styles.QR_COLOR_DARK}; "
            f"color: {styles.QR_COLOR_LIGHT}; "
            f"border: 1px solid {styles.PALETTE_CONTAINER};"
        )
        self.lbl_preview.setMinimumSize(400, 300)
        self.lbl_preview.setScaledContents(False)  # We'll scale the pixmap manually
        preview_layout.addWidget(self.lbl_preview)

        right_layout.addWidget(preview_group, stretch=2)

        # Result Group
        result_group = QGroupBox("Detected Content")
        result_layout = QVBoxLayout(result_group)

        self.txt_result = QTextEdit()
        self.txt_result.setReadOnly(True)
        self.txt_result.setPlaceholderText("Decoded QR content will appear here...")
        result_layout.addWidget(self.txt_result)

        self.btn_copy = QPushButton("Copy to Clipboard")
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        self.btn_copy.setEnabled(False)
        result_layout.addWidget(self.btn_copy)

        right_layout.addWidget(result_group, stretch=1)

        main_layout.addWidget(right_panel, stretch=2)

    @Slot()
    def open_file(self):
        """Opens a file dialog to select an image."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Image",
            "",
            config.IMAGE_FILE_FILTER,
        )

        if file_path:
            self.process_image(file_path)

    def process_image(self, file_path: str):
        """
        Starts asynchronous image loading and QR detection.
        """
        # Show loading state
        self.lbl_preview.setText("Loading image...")
        self.txt_result.clear()
        self.btn_copy.setEnabled(False)
        self.btn_open.setEnabled(False)

        # Start worker
        worker = ImageProcessingWorker(file_path)
        worker.signals.result.connect(self.handle_processing_result)
        worker.signals.error.connect(self.handle_processing_error)
        worker.signals.finished.connect(lambda: self.btn_open.setEnabled(True))
        self.threadpool.start(worker)

    @Slot(dict)
    def handle_processing_result(self, result: dict):
        """
        Handles the result from the image processing worker.
        """
        if result["error"]:
            QMessageBox.critical(self, "Error", result["error"])
            self.lbl_preview.setText("Failed to load image")
            return

        img = result["image"]

        # Update Preview
        # Convert BGR (OpenCV) -> RGB (Qt)
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_img.shape
        bytes_per_line = ch * w
        qt_image = QImage(
            rgb_img.data, w, h, bytes_per_line, QImage.Format.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(qt_image)

        # Scale pixmap to fit label if too large, keeping aspect ratio
        if (
            pixmap.width() > self.lbl_preview.width()
            or pixmap.height() > self.lbl_preview.height()
        ):
            pixmap = pixmap.scaled(
                self.lbl_preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )

        self.lbl_preview.setPixmap(pixmap)
        self.lbl_preview.setText("")  # Clear text

        # Update result text
        if result["qr_data"]:
            self.txt_result.setText(result["qr_data"])
            self.btn_copy.setEnabled(True)
        else:
            self.txt_result.setText("No QR code detected.")
            self.btn_copy.setEnabled(False)

    @Slot(tuple)
    def handle_processing_error(self, error_info):
        """Handles errors from the worker."""
        _, value, _ = error_info
        QMessageBox.critical(self, "Error", f"Processing failed: {value}")
        self.lbl_preview.setText("Error loading image")
        self.btn_copy.setEnabled(False)

    @Slot()
    def copy_to_clipboard(self):
        """Copies the result text to clipboard."""
        clipboard = QGuiApplication.clipboard()
        clipboard.setText(self.txt_result.toPlainText())
