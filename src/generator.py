"""
src/generator.py
Handles the QR Code generation logic and UI.
Uses the 'segno' library to generate high-quality QR codes.
"""

import io
from typing import Optional

import segno
from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class GeneratorTab(QWidget):
    """
    A self-contained widget for configuring, previewing, and saving QR codes.
    """

    def __init__(self):
        super().__init__()
        self.current_qr: Optional[segno.QRCode] = None
        self.init_ui()

    def init_ui(self):
        """Setup the user interface layout."""
        main_layout = QHBoxLayout(self)

        # --- Left Column: Configuration ---
        config_panel = QWidget()
        config_layout = QVBoxLayout(config_panel)
        config_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Input Group
        input_group = QGroupBox("Content")
        input_form = QFormLayout(input_group)
        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("Enter URL or text...")
        self.text_input.textChanged.connect(self.refresh_preview)
        input_form.addRow("Data:", self.text_input)
        config_layout.addWidget(input_group)

        # Settings Group
        settings_group = QGroupBox("Settings")
        settings_form = QFormLayout(settings_group)

        # Error Correction Level
        self.error_combo = QComboBox()
        self.error_combo.addItems(["L (Low)", "M (Medium)", "Q (Quartile)", "H (High)"])
        self.error_combo.setCurrentIndex(1)  # Default to Medium
        self.error_combo.currentIndexChanged.connect(self.refresh_preview)
        settings_form.addRow("Error Correction:", self.error_combo)

        # Scale (Pixel size)
        self.scale_spin = QSpinBox()
        self.scale_spin.setRange(1, 50)
        self.scale_spin.setValue(10)
        self.scale_spin.valueChanged.connect(self.refresh_preview)
        settings_form.addRow("Scale:", self.scale_spin)

        # Border (Quiet Zone)
        self.border_spin = QSpinBox()
        self.border_spin.setRange(0, 20)
        self.border_spin.setValue(4)
        self.border_spin.valueChanged.connect(self.refresh_preview)
        settings_form.addRow("Border:", self.border_spin)

        config_layout.addWidget(settings_group)

        # Actions
        self.btn_save = QPushButton("Save QR Code")
        self.btn_save.clicked.connect(self.save_qr)
        self.btn_save.setEnabled(False)  # Disabled until content exists
        config_layout.addWidget(self.btn_save)

        # Add stretch to push everything up
        config_layout.addStretch()

        # --- Right Column: Preview ---
        preview_panel = QGroupBox("Preview")
        preview_layout = QVBoxLayout(preview_panel)
        self.lbl_preview = QLabel("Enter text to generate QR")
        self.lbl_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview.setStyleSheet(
            "background-color: #f0f0f0; border: 1px solid #ccc;"
        )
        self.lbl_preview.setMinimumSize(300, 300)
        preview_layout.addWidget(self.lbl_preview)

        # Add panels to main layout
        main_layout.addWidget(config_panel, stretch=1)
        main_layout.addWidget(preview_panel, stretch=2)

    @Slot()
    def refresh_preview(self):
        """Generates the QR code in memory and updates the preview label."""
        content = self.text_input.text().strip()

        if not content:
            self.lbl_preview.setText("Enter text to generate QR")
            self.lbl_preview.setPixmap(QPixmap())
            self.current_qr = None
            self.btn_save.setEnabled(False)
            return

        try:
            # Map combo index to error level char
            error_map = {0: "L", 1: "M", 2: "Q", 3: "H"}
            error_level = error_map[self.error_combo.currentIndex()]

            # Generate using Segno
            self.current_qr = segno.make(content, error=error_level)

            # Render to a memory buffer (byte stream) as PNG for display
            buff = io.BytesIO()
            self.current_qr.save(
                buff,
                kind="png",
                scale=self.scale_spin.value(),
                border=self.border_spin.value(),
                dark="black",
                light="white",
            )
            buff.seek(0)

            # Convert bytes to QImage -> QPixmap
            qimg = QImage.fromData(buff.getvalue())
            pixmap = QPixmap.fromImage(qimg)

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
            self.btn_save.setEnabled(True)

        except Exception as e:
            self.lbl_preview.setText(f"Error: {str(e)}")

    @Slot()
    def save_qr(self):
        """Opens a file dialog to save the generated QR code."""
        if not self.current_qr:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save QR Code",
            "qr_code.svg",
            "SVG Image (*.svg);;PNG Image (*.png);;PDF Document (*.pdf)",
        )

        if file_path:
            try:
                # Determine format from extension, default to svg
                scale = self.scale_spin.value()
                border = self.border_spin.value()

                self.current_qr.save(file_path, scale=scale, border=border)
                QMessageBox.information(self, "Success", f"Saved to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save file:\n{str(e)}")
