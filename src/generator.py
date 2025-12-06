# src/generator.py

"""
UI Module for the QR Generator tab.
Responsible only for UI layout and user interaction.
Delegates logic to background workers and retrieves constants from config.
"""

import time
from typing import Any, Dict, Optional

import segno
from PySide6.QtCore import QEvent, Qt, QThreadPool, QUrl, Slot
from PySide6.QtGui import QDesktopServices, QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src import config, dialogs, styles
from src.content_builder import CONTENT_BUILDERS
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
        self._last_valid_type_index = 0  # Track last valid selection
        self.init_ui()
        self._connect_feature_manager()

    def init_ui(self):
        """Setup the user interface layout using config constants."""
        main_layout = QHBoxLayout(self)

        # --- Left Column: Configuration ---
        config_panel = QWidget()
        config_layout = QVBoxLayout(config_panel)
        config_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Add UI components via composition methods
        input_group = self._create_input_area()
        config_layout.addWidget(input_group)

        settings_group = self._create_settings_panel()
        config_layout.addWidget(settings_group)

        self.btn_save = QPushButton("Save QR Code")
        self.btn_save.clicked.connect(self.save_qr)
        self.btn_save.setEnabled(False)  # Disabled until content exists
        config_layout.addWidget(self.btn_save)

        config_layout.addStretch()

        # --- Right Column: Preview ---
        preview_panel = self._create_preview_area()

        # Add panels to main layout
        main_layout.addWidget(config_panel, stretch=1)
        main_layout.addWidget(preview_panel, stretch=2)

        # Initialize state
        self._refresh_ui_locks()
        self.on_type_changed()

    def _connect_feature_manager(self):
        """Connect to FeatureManager signals for premium activation."""
        from src.services.feature_manager import get_feature_manager
        
        feature_manager = get_feature_manager()
        feature_manager.premium_activated.connect(self._on_premium_activated)

    def _on_premium_activated(self):
        """Handle premium features activation - refresh UI to remove locks."""
        self._refresh_ui_locks()
        
    def _refresh_ui_locks(self):
        """Refresh combo box items to show/hide lock icons based on premium status."""
        # Store current selection
        current_text = self.type_combo.currentText()
        
        # Clear and rebuild combo box items
        self.type_combo.blockSignals(True)
        self.type_combo.clear()
        
        for display_name, type_info in config.QR_TYPES.items():
            is_premium = type_info.get("premium", False)
            if is_premium and not config.IS_PRO_VERSION:
                # Add lock icon to premium items in free version
                self.type_combo.addItem(f"🔒 {display_name}")
            else:
                self.type_combo.addItem(display_name)
        
        # Restore selection or default to first item
        index = self.type_combo.findText(current_text)
        if index >= 0:
            self.type_combo.setCurrentIndex(index)
        else:
            self.type_combo.setCurrentIndex(0)
        
        self.type_combo.blockSignals(False)
        
        # Also refresh error level combo
        current_error = self.error_combo.currentText()
        self.error_combo.blockSignals(True)
        self.error_combo.clear()
        
        for display_name, level_info in config.QR_ERROR_LEVELS.items():
            is_premium = level_info.get("premium", False)
            if is_premium and not config.IS_PRO_VERSION:
                self.error_combo.addItem(f"🔒 {display_name}")
            else:
                self.error_combo.addItem(display_name)
        
        # Restore selection or default
        index = self.error_combo.findText(current_error)
        if index >= 0:
            self.error_combo.setCurrentIndex(index)
        else:
            self.error_combo.setCurrentIndex(config.DEFAULT_ERROR_LEVEL_INDEX)
        
        self.error_combo.blockSignals(False)
        
        # Refresh format combo
        current_format = self.format_combo.currentText()
        self.format_combo.blockSignals(True)
        self.format_combo.clear()
        
        for display_name, format_info in config.OUTPUT_FORMATS.items():
            is_premium = format_info.get("premium", False)
            if is_premium and not config.IS_PRO_VERSION:
                self.format_combo.addItem(f"🔒 {display_name}")
            else:
                self.format_combo.addItem(display_name)
        
        # Restore selection or default to first
        index = self.format_combo.findText(current_format)
        if index >= 0:
            self.format_combo.setCurrentIndex(index)
        else:
            self.format_combo.setCurrentIndex(0)
        
        self.format_combo.blockSignals(False)

    def _create_input_area(self) -> QGroupBox:
        """
        Create the input area with QR type selector and dynamic content stack.

        Returns:
            QGroupBox containing type selector and input widgets.
        """
        input_group = QGroupBox("Content")
        input_form = QFormLayout(input_group)

        # Type Selector
        self.type_combo = QComboBox()
        self.type_combo.addItems(list(config.QR_TYPES.keys()))
        self.type_combo.currentIndexChanged.connect(self._on_type_selection_changed)
        input_form.addRow("Type:", self.type_combo)

        # Dynamic Content Area
        self.content_stack = QStackedWidget()

        # Page 0: Text Input
        self.text_input = QPlainTextEdit()
        self.text_input.setPlaceholderText("Enter URL or text...")
        self.text_input.setMaximumHeight(80)
        self.text_input.textChanged.connect(self.on_text_changed)
        self.content_stack.addWidget(self.text_input)

        # Page 1: Summary Display (for complex types)
        self.summary_display = QPlainTextEdit()
        self.summary_display.setReadOnly(True)
        self.summary_display.setPlaceholderText("Click to configure details...")
        self.summary_display.setMaximumHeight(80)
        # Install event filter to handle clicks
        self.summary_display.installEventFilter(self)
        self.summary_display.viewport().installEventFilter(self)
        self.content_stack.addWidget(self.summary_display)

        input_form.addRow("Input:", self.content_stack)

        return input_group

    def _create_settings_panel(self) -> QGroupBox:
        """
        Create the settings panel with error correction, scale, and border controls.

        Returns:
            QGroupBox containing all QR generation settings widgets.
        """
        settings_group = QGroupBox("Settings")
        settings_form = QFormLayout(settings_group)

        # Error Correction Level
        self.error_combo = QComboBox()
        self.error_combo.addItems(list(config.QR_ERROR_LEVELS.keys()))
        self.error_combo.setCurrentIndex(config.DEFAULT_ERROR_LEVEL_INDEX)
        self._last_valid_error_index = config.DEFAULT_ERROR_LEVEL_INDEX
        self.error_combo.currentIndexChanged.connect(self._on_error_level_changed)

        # Help Button
        self.help_button = QPushButton("?")
        self.help_button.setFixedSize(24, 24)
        self.help_button.setToolTip("Click for help on Error Correction Levels")
        self.help_button.setStyleSheet(styles.HELP_BUTTON_CSS)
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

        # Format Selection
        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "SVG"])
        self.format_combo.setCurrentIndex(0)  # Default to PNG
        self._last_valid_format_index = 0
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)

        # Format Help Button
        self.help_formats_button = QPushButton("?")
        self.help_formats_button.setFixedSize(24, 24)
        self.help_formats_button.setToolTip("Click for help on File Formats")
        self.help_formats_button.setStyleSheet(styles.HELP_BUTTON_CSS)
        self.help_formats_button.clicked.connect(self.open_help_formats_file)

        # Layout for Format + Help
        format_layout = QHBoxLayout()
        format_layout.addWidget(self.format_combo)
        format_layout.addWidget(self.help_formats_button)
        format_layout.setContentsMargins(0, 0, 0, 0)

        settings_form.addRow("Format:", format_layout)

        return settings_group

    def _create_preview_area(self) -> QGroupBox:
        """
        Create the preview area with QR code display label.

        Returns:
            QGroupBox containing the preview label.
        """
        preview_panel = QGroupBox("Preview")
        preview_layout = QVBoxLayout(preview_panel)

        self.lbl_preview = QLabel("Enter text to generate QR")
        self.lbl_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview.setStyleSheet(
            f"background-color: {styles.PALETTE_CONTAINER}; "
            f"border: 1px solid {styles.PALETTE_ACCENT};"
        )
        self.lbl_preview.setMinimumSize(300, 300)
        preview_layout.addWidget(self.lbl_preview)

        return preview_panel

    def eventFilter(self, source, event):
        """Handle click events on the summary display."""
        # Safety check for teardown/initialization states
        if not hasattr(self, "summary_display"):
            return super().eventFilter(source, event)

        if (
            source == self.summary_display or source == self.summary_display.viewport()
        ) and event.type() == QEvent.Type.MouseButtonRelease:
            self.open_input_dialog()
            return True
        return super().eventFilter(source, event)

    @Slot()
    def _on_type_selection_changed(self, index: int):
        """Intercept type selection to check for locked premium features."""
        item_text = self.type_combo.itemText(index)
        
        # Check if this is a locked item (starts with lock emoji)
        if item_text.startswith("🔒"):
            # Block the change and revert to last valid selection
            self.type_combo.blockSignals(True)
            self.type_combo.setCurrentIndex(self._last_valid_type_index)
            self.type_combo.blockSignals(False)
            
            # Show activation dialog
            self._show_activation_dialog()
            return
        
        # Valid selection - update tracking and proceed
        self._last_valid_type_index = index
        self.on_type_changed()

    def _on_error_level_changed(self, index: int):
        """Intercept error level selection to check for locked premium features."""
        item_text = self.error_combo.itemText(index)
        
        # Check if this is a locked item (starts with lock emoji)
        if item_text.startswith("🔒"):
            # Block the change and revert to last valid selection
            self.error_combo.blockSignals(True)
            self.error_combo.setCurrentIndex(self._last_valid_error_index)
            self.error_combo.blockSignals(False)
            
            # Show activation dialog
            self._show_activation_dialog()
            return
        
        # Valid selection - update tracking and proceed
        self._last_valid_error_index = index
        self.schedule_preview_refresh()

    def _on_format_changed(self, index: int):
        """Intercept format selection to check for locked premium features."""
        item_text = self.format_combo.itemText(index)
        
        # Check if this is a locked item (starts with lock emoji)
        if item_text.startswith("🔒"):
            # Block the change and revert to last valid selection
            self.format_combo.blockSignals(True)
            self.format_combo.setCurrentIndex(self._last_valid_format_index)
            self.format_combo.blockSignals(False)
            
            # Show activation dialog
            self._show_activation_dialog()
            return
        
        # Valid selection - update tracking
        self._last_valid_format_index = index

    def _show_activation_dialog(self):
        """Show the license activation dialog."""
        from src.services.feature_manager import get_feature_manager
        from src.services.license_storage import set_license_key
        
        dialog = dialogs.LicenseActivationDialog(parent=self)
        
        if dialog.exec():
            license_key = dialog.get_license_key()
            
            # Save license to disk
            if set_license_key(license_key):
                # Activate premium features
                feature_manager = get_feature_manager()
                if feature_manager.activate_premium():
                    QMessageBox.information(
                        self,
                        "Premium Activated",
                        "Premium features have been activated successfully!\n"
                        "You now have access to all premium features."
                    )
                else:
                    QMessageBox.warning(
                        self,
                        "Activation Failed",
                        "Failed to activate premium features. Please contact support."
                    )
            else:
                QMessageBox.warning(
                    self,
                    "Save Failed",
                    "Failed to save license key. Please try again."
                )

    def on_type_changed(self):
        """Handle QR type change."""
        # Remove lock emoji if present
        item_text = self.type_combo.currentText()
        if not item_text:
            return  # No item selected
        
        clean_text = item_text.replace("🔒 ", "")
        type_info = config.QR_TYPES.get(clean_text)
        if not type_info:
            return  # Invalid type
        
        qr_type_key = type_info["id"]

        # Reset state
        self.current_qr = None
        self.raw_data = None
        self.lbl_preview.setText("Enter content to generate QR")
        self.lbl_preview.setPixmap(QPixmap())
        self.btn_save.setEnabled(False)

        self.text_input.clear()
        self.summary_display.clear()

        # Toggle visibility via Stack
        if qr_type_key == config.QR_TYPE_TEXT:
            self.content_stack.setCurrentIndex(0)
        else:
            self.content_stack.setCurrentIndex(1)
            # Auto-trigger dialog
            self.open_input_dialog()

    @Slot()
    def on_text_changed(self):
        """Handle text input changes for simple text type."""
        if self.content_stack.currentIndex() == 0:
            self.schedule_preview_refresh()

    @Slot()
    def open_input_dialog(self):
        """Open the appropriate input dialog for the selected QR type."""
        item_text = self.type_combo.currentText()
        if not item_text:
            return
        
        clean_text = item_text.replace("🔒 ", "")
        type_info = config.QR_TYPES.get(clean_text)
        if not type_info:
            return
        
        qr_type_key = type_info["id"]
        dialog_class = dialogs.get_dialog_class(qr_type_key)

        if not dialog_class:
            return

        dialog = dialog_class(parent=self)
        if self.raw_data:
            dialog.set_data(self.raw_data)  # type: ignore[attr-defined]
        if dialog.exec():
            self.raw_data = dialog.get_data()  # type: ignore[attr-defined]
            self._update_summary_display()
            self.schedule_preview_refresh()

    def _update_summary_display(self):
        """Update the summary display with formatted data."""
        if not self.raw_data:
            self.summary_display.clear()
            return

        summary = []
        for key, value in self.raw_data.items():
            # Format key nicely (e.g. "email" -> "Email")
            formatted_key = key.replace("_", " ").title()
            summary.append(f"{formatted_key}: {value}")

        self.summary_display.setPlainText("\n".join(summary))

    @Slot()
    def schedule_preview_refresh(self):
        """Prepares parameters and starts the async worker to generate the QR code."""
        item_text = self.type_combo.currentText()
        if not item_text:
            return
        
        clean_text = item_text.replace("🔒 ", "")
        type_info = config.QR_TYPES.get(clean_text)
        if not type_info:
            return
        
        qr_type_key = type_info["id"]
        content = None

        # Determine content based on type
        if qr_type_key == config.QR_TYPE_TEXT:
            text = self.text_input.toPlainText().strip()
            if text:
                content = text
        elif self.raw_data:
            builder = CONTENT_BUILDERS.get(qr_type_key)
            if builder:
                content = builder.build(self.raw_data)

        if not content:
            self.lbl_preview.setText("Enter content to generate QR")
            self.lbl_preview.setPixmap(QPixmap())
            self.current_qr = None
            self.btn_save.setEnabled(False)
            return

        # Retrieve settings from UI
        selected_label = self.error_combo.currentText().replace("🔒 ", "")
        error_level_info = config.QR_ERROR_LEVELS.get(selected_label, {"value": "M"})
        error_level = error_level_info["value"] if isinstance(error_level_info, dict) else error_level_info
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

        # Determine format and directory
        fmt = self.format_combo.currentText().lower()
        if fmt == "png":
            save_dir = config.SAVE_DIR_PNG
        else:
            save_dir = config.SAVE_DIR_SVG

        # Ensure directory exists
        save_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename with timestamp (nanoseconds for uniqueness)

        timestamp = time.time_ns()
        filename = f"qr_{timestamp}.{fmt}"
        file_path = str(save_dir / filename)

        scale = self.scale_spin.value()
        border = self.border_spin.value()

        # Disable button to prevent double-save
        self.btn_save.setEnabled(False)

        worker = QRSaverWorker(self.current_qr, file_path, scale, border)
        worker.signals.result.connect(self.handle_save_success)
        worker.signals.error.connect(self.handle_worker_error)
        # Ensure button is re-enabled on finish
        worker.signals.finished.connect(self.on_save_finished)
        self.threadpool.start(worker)

    @Slot(object)
    def handle_save_success(self, file_path):
        """Notifies the user that the file was saved successfully."""
        QMessageBox.information(self, "Success", f"Saved to {file_path}")

    def reset_fields(self):
        """Reset all input fields and state."""
        self.current_qr = None
        self.raw_data = None
        self.text_input.clear()
        self.summary_display.clear()
        self.lbl_preview.setText("Enter content to generate QR")
        self.lbl_preview.setPixmap(QPixmap())
        self.btn_save.setEnabled(False)
        self.type_combo.setCurrentIndex(0)

    @Slot()
    def open_help_file(self):
        """Opens the help HTML file in the default web browser."""
        url = QUrl.fromLocalFile(str(config.HELP_FILE_PATH))
        QDesktopServices.openUrl(url)

    @Slot()
    def on_save_finished(self):
        """Re-enables the save button after the worker finishes."""
        self.btn_save.setEnabled(True)

    @Slot()
    def open_help_formats_file(self):
        """Opens the help HTML file for formats in the default web browser."""
        url = QUrl.fromLocalFile(str(config.HELP_FORMATS_FILE_PATH))
        QDesktopServices.openUrl(url)
