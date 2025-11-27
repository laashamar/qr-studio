# src/generator.py

"""
UI Module for the QR Generator tab.
Responsible only for UI layout and user interaction.
Delegates logic to background workers and retrieves constants from config.
"""

from typing import Any, Dict, Optional

import segno
from PySide6.QtCore import Qt, QThreadPool, QUrl, Slot
from PySide6.QtGui import QDesktopServices, QImage, QPixmap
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
from segno import helpers

from src import config, dialogs
from src.workers import QRGeneratorWorker, QRSaverWorker


class GeneratorTab(QWidget):
    """
    A self-contained widget for configuring, previewing, and saving QR codes.
    Strictly handles UI concerns; logic is offloaded to workers.
    """

    def __init__(self):
        super().__init__()
        self.current_qr: Optional[segno.QRCode] = None
        self.threadpool = QThreadPool()
        self.raw_data: Optional[Dict[str, Any]] = None
        self.init_ui()

    def init_ui(self):
        """Setup the user interface layout using config constants."""
        main_layout = QHBoxLayout(self)

        # --- Left Column: Configuration ---
        config_panel = QWidget()
        config_layout = QVBoxLayout(config_panel)
        config_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Input Group
        input_group = QGroupBox("Content")
        input_form = QFormLayout(input_group)

        # Type Selector
        self.type_combo = QComboBox()
        self.type_combo.addItems(list(config.QR_TYPES.keys()))
        self.type_combo.currentIndexChanged.connect(self.on_type_changed)
        input_form.addRow("Type:", self.type_combo)

        # Summary / Display
        self.lbl_summary = QLineEdit()
        self.lbl_summary.setReadOnly(True)
        self.lbl_summary.setPlaceholderText("No content set")
        input_form.addRow("Data:", self.lbl_summary)

        # Edit Button (for complex types)
        self.btn_edit = QPushButton("Edit Content")
        self.btn_edit.clicked.connect(self.open_input_dialog)
        input_form.addRow("", self.btn_edit)

        # Direct Text Input (for simple text)
        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("Enter URL or text...")
        self.text_input.textChanged.connect(self.on_text_changed)
        input_form.addRow("Text:", self.text_input)

        config_layout.addWidget(input_group)

        # Settings Group
        settings_group = QGroupBox("Settings")
        settings_form = QFormLayout(settings_group)

        # Error Correction Level
        self.error_combo = QComboBox()
        # Load items from config keys
        self.error_combo.addItems(list(config.QR_ERROR_LEVELS.keys()))
        self.error_combo.setCurrentIndex(config.DEFAULT_ERROR_LEVEL_INDEX)
        self.error_combo.currentIndexChanged.connect(self.schedule_preview_refresh)

        # Help Button
        self.help_button = QPushButton("?")
        self.help_button.setFixedSize(24, 24)
        self.help_button.setToolTip("Click for help on Error Correction Levels")
        self.help_button.setStyleSheet(
            """
            QPushButton {
                background-color: black;
                color: white;
                border-radius: 12px;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover {
                background-color: #333;
            }
            """
        )
        self.help_button.clicked.connect(self.open_help_file)

        # Layout for Error Correction + Help
        error_layout = QHBoxLayout()
        error_layout.addWidget(self.error_combo)
        error_layout.addWidget(self.help_button)
        error_layout.setContentsMargins(0, 0, 0, 0)

        settings_form.addRow("Error Correction:", error_layout)

        # Scale (Pixel size)
        self.scale_spin = QSpinBox()
        self.scale_spin.setRange(config.QR_SCALE_MIN, config.QR_SCALE_MAX)
        self.scale_spin.setValue(config.QR_SCALE_DEFAULT)
        self.scale_spin.valueChanged.connect(self.schedule_preview_refresh)
        settings_form.addRow("Scale:", self.scale_spin)

        # Border (Quiet Zone)
        self.border_spin = QSpinBox()
        self.border_spin.setRange(config.QR_BORDER_MIN, config.QR_BORDER_MAX)
        self.border_spin.setValue(config.QR_BORDER_DEFAULT)
        self.border_spin.valueChanged.connect(self.schedule_preview_refresh)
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
            f"background-color: {config.PALETTE_CONTAINER}; "
            f"border: 1px solid {config.PALETTE_ACCENT};"
        )
        self.lbl_preview.setMinimumSize(300, 300)
        preview_layout.addWidget(self.lbl_preview)

        # Add panels to main layout
        main_layout.addWidget(config_panel, stretch=1)
        main_layout.addWidget(preview_panel, stretch=2)

        # Initialize state
        self.on_type_changed()

    @Slot()
    def on_type_changed(self):
        """Handle QR type change."""
        qr_type_key = config.QR_TYPES[self.type_combo.currentText()]

        # Reset state
        self.current_qr = None
        self.raw_data = None
        self.lbl_preview.setText("Enter content to generate QR")
        self.lbl_preview.setPixmap(QPixmap())
        self.btn_save.setEnabled(False)
        self.lbl_summary.clear()
        self.text_input.clear()

        # Toggle visibility
        if qr_type_key == config.QR_TYPE_TEXT:
            self.text_input.setVisible(True)
            self.btn_edit.setVisible(False)
            self.lbl_summary.setVisible(False)
        else:
            self.text_input.setVisible(False)
            self.btn_edit.setVisible(True)
            self.lbl_summary.setVisible(True)

    @Slot()
    def on_text_changed(self):
        """Handle text input changes for simple text type."""
        if self.text_input.isVisible():
            self.schedule_preview_refresh()

    @Slot()
    def open_input_dialog(self):
        """Open the appropriate input dialog for the selected QR type."""
        qr_type_key = config.QR_TYPES[self.type_combo.currentText()]
        dialog_class = dialogs.get_dialog_class(qr_type_key)

        if not dialog_class:
            return

        dialog = dialog_class(parent=self)
        if dialog.exec():
            self.raw_data = dialog.get_data()
            self.lbl_summary.setText(str(self.raw_data))
            self.schedule_preview_refresh()

    @Slot()
    def schedule_preview_refresh(self):
        """Prepares parameters and starts the async worker to generate the QR code."""
        qr_type_key = config.QR_TYPES[self.type_combo.currentText()]
        content = None

        # Determine content based on type
        if qr_type_key == config.QR_TYPE_TEXT:
            text = self.text_input.text().strip()
            if text:
                content = text
        elif self.raw_data:
            if qr_type_key == config.QR_TYPE_WIFI:
                content = helpers.make_wifi_data(
                    ssid=self.raw_data["ssid"],
                    password=self.raw_data["password"],
                    security=(
                        self.raw_data["encryption"]
                        if self.raw_data["encryption"] != "nopass"
                        else None
                    ),
                )
            elif qr_type_key == config.QR_TYPE_VCARD:
                content = helpers.make_vcard_data(
                    name=self.raw_data["name"],
                    displayname=self.raw_data["name"],
                    email=self.raw_data.get("email"),
                    phone=self.raw_data.get("phone"),
                )
            elif qr_type_key == config.QR_TYPE_EMAIL:
                try:
                    content = helpers.make_email_data(
                        to=self.raw_data["email"],
                        subject=self.raw_data["subject"],
                        body=self.raw_data["body"],
                    )
                except AttributeError:
                    content = f"mailto:{self.raw_data['email']}"
            elif qr_type_key == config.QR_TYPE_PHONE:
                content = f"tel:{self.raw_data['phone']}"
            elif qr_type_key == config.QR_TYPE_SMS:
                content = (
                    f"sms:{self.raw_data['phone']}?body={self.raw_data['message']}"
                )

        if not content:
            self.lbl_preview.setText("Enter content to generate QR")
            self.lbl_preview.setPixmap(QPixmap())
            self.current_qr = None
            self.btn_save.setEnabled(False)
            return

        # Retrieve settings from UI
        selected_label = self.error_combo.currentText()
        error_level = config.QR_ERROR_LEVELS.get(selected_label, "M")
        scale = self.scale_spin.value()
        border = self.border_spin.value()

        # Offload logic to worker
        worker = QRGeneratorWorker(content, error_level, scale, border)
        worker.signals.result.connect(self.handle_generation_result)
        worker.signals.error.connect(self.handle_worker_error)
        self.threadpool.start(worker)

    @Slot(object)
    def handle_generation_result(self, result):
        """
        Handles the successful generation of a QR code.
        Updates the UI with the rendered image and stores the segno object.
        """
        png_data, qr_object = result
        self.current_qr = qr_object

        # Convert bytes to QImage -> QPixmap
        qimg = QImage.fromData(png_data)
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
        self.lbl_preview.setText("")
        self.btn_save.setEnabled(True)

    @Slot(tuple)
    def handle_worker_error(self, error_info):
        """Handles errors from background workers."""
        _, value, _ = error_info
        self.lbl_preview.setText(f"Error: {value}")

    @Slot()
    def save_qr(self):
        """Initiates the async saving process."""
        if not self.current_qr:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save QR Code",
            config.DEFAULT_SAVE_FILENAME,
            config.FILE_DIALOG_FILTER,
        )

        if file_path:
            scale = self.scale_spin.value()
            border = self.border_spin.value()

            # Disable button to prevent double-save
            self.btn_save.setEnabled(False)

            worker = QRSaverWorker(self.current_qr, file_path, scale, border)
            worker.signals.result.connect(self.handle_save_success)
            worker.signals.error.connect(self.handle_worker_error)
            # Ensure button is re-enabled on finish
            worker.signals.finished.connect(lambda: self.btn_save.setEnabled(True))
            self.threadpool.start(worker)

    @Slot(object)
    def handle_save_success(self, file_path):
        """Notifies the user that the file was saved successfully."""
        QMessageBox.information(self, "Success", f"Saved to {file_path}")

    @Slot()
    def open_help_file(self):
        """Opens the help HTML file in the default web browser."""
        url = QUrl.fromLocalFile(str(config.HELP_FILE_PATH))
        QDesktopServices.openUrl(url)
