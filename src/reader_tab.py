# src/reader_tab.py
"""Reader Tab UI for QR Studio.

Handles camera UI coordination, settings integration, and user interactions.
Delegates camera operations to worker modules in src.camera package.
"""

import functools

from PySide6.QtCore import Qt, QThreadPool, Slot
from PySide6.QtGui import QGuiApplication, QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src import config, styles
from src.camera.detector import CameraDetectorWorker
from src.camera.diagnostics import CameraErrorWidget
from src.camera.worker import CameraWorker
from src.logging_service import QRLogger
from src.settings import SettingsManager
from src.workers import CameraDiagnosticWorker


class ReaderTab(QWidget):
    """UI for the QR Reader.

    Displays the camera feed and detected QR content. Coordinates between
    camera workers, settings persistence, and diagnostic tools.
    """

    def __init__(self):
        super().__init__()
        self.threadpool = QThreadPool()
        self.camera_worker = None
        self.available_cameras = []  # Stores (display_name, index)
        self.logger = QRLogger()
        self.settings = SettingsManager()
        self.pending_start = False  # Flag to auto-start after detection
        self._is_operation_pending = False  # Busy flag to prevent re-entry
        self._switch_btn_connected = False  # Track signal connection state
        # store the connected callable for btn_switch so we can reliably
        # disconnect it later
        self._switch_slot = None

        self.init_ui()

        # Privacy & UX Optimization:
        # Load cached cameras to avoid scanning (and flashing lights) on startup.
        saved_cameras = self.settings.get_known_cameras()

        if saved_cameras:
            self.logger.info("Loaded cameras from cache.")
            self.handle_camera_detection(saved_cameras)

            # Restore last selection
            last_index = self.settings.get_last_used_camera_index()
            idx = self.camera_combo.findData(last_index)
            if idx != -1:
                self.camera_combo.setCurrentIndex(idx)
        else:
            # No cache: Wait for user action. Do NOT auto-scan.
            self.camera_combo.clear()

            self.camera_combo.addItem("Click Scan to detect...")
            self.camera_combo.setEnabled(False)
            self.btn_start.setEnabled(True)
            self.btn_start.setText("Scan for cameras")

    def init_ui(self):
        """Setup the user interface layout."""
        main_layout = QHBoxLayout(self)

        # --- Left Column: Camera Feed Stack ---
        feed_panel = QGroupBox("Camera Feed")
        feed_layout = QVBoxLayout(feed_panel)

        self.feed_stack = QStackedWidget()

        # Page 0: Video Feed
        self.lbl_feed = QLabel("Camera Off")
        self.lbl_feed.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_feed.setStyleSheet(
            f"background-color: {styles.QR_COLOR_DARK}; "
            f"color: {styles.QR_COLOR_LIGHT}; "
            f"border: 1px solid {styles.PALETTE_CONTAINER};"
        )
        self.lbl_feed.setMinimumSize(*styles.CAMERA_FEED_MIN_SIZE)
        self.lbl_feed.setScaledContents(True)
        self.feed_stack.addWidget(self.lbl_feed)

        # Page 1: Error Widget
        self.error_widget = CameraErrorWidget()
        self.error_widget.btn_diagnose.clicked.connect(self.run_diagnostics)
        self.feed_stack.addWidget(self.error_widget)

        feed_layout.addWidget(self.feed_stack)

        # Controls under the feed
        controls_layout = QHBoxLayout()

        # Camera Selection Dropdown
        self.camera_combo = QComboBox()
        self.camera_combo.setToolTip("Select the camera device to use.")
        self.camera_combo.addItem("Searching for cameras...")
        self.camera_combo.setEnabled(False)
        controls_layout.addWidget(self.camera_combo)

        self.btn_start = QPushButton("Scan for cameras")
        self.btn_start.clicked.connect(self.start_camera)
        self.btn_start.setEnabled(False)  # Disabled until camera list found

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

    def start_camera_detection(self):
        """Starts the asynchronous worker to find available camera devices."""
        if self._is_operation_pending:
            self.logger.warning("Operation ignored - Camera operation already pending.")
            return

        self._is_operation_pending = True
        detector = CameraDetectorWorker()
        detector.signals.result.connect(self.handle_camera_detection)
        detector.signals.error.connect(self.handle_error)
        self.threadpool.start(detector)

    @Slot(list)
    def handle_camera_detection(self, camera_list: list):
        """Populates the camera selection dropdown and persists results."""
        self._is_operation_pending = False
        self.available_cameras = camera_list
        self.camera_combo.clear()

        # Persist results
        if camera_list:
            self.settings.set_known_cameras(camera_list)

        if not camera_list:
            self.camera_combo.addItem("No cameras found")
            self.camera_combo.setEnabled(False)
            self.lbl_feed.setText("No cameras detected.")

            self.btn_start.setEnabled(True)  # Allow retry
            self.btn_start.setText("Scan for cameras")
            self.pending_start = False
            return

        # Populate combo box
        for name, index in camera_list:
            self.camera_combo.addItem(name, userData=index)

        self.camera_combo.setEnabled(True)
        self.btn_start.setEnabled(True)

        # Resume flow if user clicked Start
        if self.pending_start:
            self.pending_start = False
            # Check if we have a preference, otherwise default to 0
            last_index = self.settings.get_last_used_camera_index()
            idx = self.camera_combo.findData(last_index)
            if idx != -1:
                self.camera_combo.setCurrentIndex(idx)
            else:
                self.camera_combo.setCurrentIndex(0)

            # Do NOT auto-start. Just update UI to ready state.
            self.lbl_feed.setText("Cameras found. Select one and click Start.")
            self.btn_start.setText("Start Camera")
            self.logger.info(
                f"Camera detection complete. Found {len(camera_list)} devices."
            )
        else:
            self.lbl_feed.setText("Ready to start camera.")
            self.btn_start.setText("Start Camera")
            self.logger.info(
                f"Camera detection complete. Found {len(camera_list)} devices."
            )

    @Slot()
    def start_camera(self):
        """Starts the camera worker."""
        # LAZY LOADING: If we have no cameras, scan first.
        if not self.available_cameras:
            self.lbl_feed.setText("Detecting cameras... Please wait.")
            self.btn_start.setEnabled(False)
            self.pending_start = True  # Queue the update action (not start)
            self.start_camera_detection()
            return

        if self.camera_worker is not None:
            return

        if self._is_operation_pending:
            self.logger.warning("Operation ignored - Camera operation already pending.")
            return

        self._is_operation_pending = True

        # Get the selected camera index from the combo box data
        selected_index = self.camera_combo.currentData()
        if selected_index is None:
            # Fallback if combo is empty/invalid state
            self._is_operation_pending = False
            self.pending_start = True
            self.start_camera_detection()
            return

        # Persist selection
        self.settings.set_last_used_camera_index(selected_index)

        self.camera_worker = CameraWorker(camera_index=selected_index)
        self.camera_worker.signals.frame_captured.connect(self.update_feed)
        self.camera_worker.signals.code_detected.connect(self.handle_detection)
        self.camera_worker.signals.error.connect(self.handle_error)
        self.camera_worker.signals.finished.connect(self.on_camera_stopped)

        self.threadpool.start(self.camera_worker)

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.camera_combo.setEnabled(False)
        self.lbl_feed.setText(f"Starting {self.camera_combo.currentText()}...")
        self.logger.info(f"User started Camera Index {selected_index}")

    @Slot()
    def stop_camera(self):
        """Stops the camera worker."""
        if self.camera_worker:
            self.camera_worker.stop()
            # The finished signal will handle UI reset
            self.camera_worker = None
            self.logger.info("User stopped camera.")

    @Slot(QImage)
    def update_feed(self, image):
        """Updates the video feed label with the new frame."""
        pixmap = QPixmap.fromImage(image)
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
        self._is_operation_pending = False
        _, value, _ = error_info
        self.stop_camera()

        err_str = str(value)

        # Auto-Recovery: If camera open failed, it might be a stale cache.
        # "Could not open camera" is the specific message from CameraWorker.
        if config.ERR_MSG_CAMERA_OPEN_FAILED in err_str:
            self.logger.warning(
                "Camera open failed. Cache might be stale. Re-scanning."
            )
            self.lbl_feed.setText("Camera missing. Refreshing list...")
            # We don't set pending_start here to avoid infinite loops if
            # hardware is broken.
            # We just refresh the list so the user sees the current reality.
            self.start_camera_detection()
            return

        # Switch to error view for other errors
        self.error_widget.msg_label.setText(err_str)
        self.error_widget.spinner.hide()
        self.error_widget.btn_diagnose.show()
        self.error_widget.btn_switch.hide()
        self.feed_stack.setCurrentIndex(1)

    @Slot()
    def run_diagnostics(self):
        """Starts the diagnostic worker."""
        # UI Update: Scanning state
        self.error_widget.btn_diagnose.hide()
        self.error_widget.btn_switch.hide()
        self.error_widget.spinner.show()
        self.error_widget.msg_label.setText("Scanning for cameras...")

        # Start Worker
        worker = CameraDiagnosticWorker()
        worker.signals.result.connect(self.handle_diagnostic_result)
        self.threadpool.start(worker)

    @Slot(dict)
    def handle_diagnostic_result(self, report):
        """Processes the diagnostic report."""
        self.error_widget.spinner.hide()
        self.error_widget.btn_diagnose.show()

        available_cameras = [idx for idx, info in report.items() if info["available"]]

        if available_cameras:
            # Scenario A: Working cameras found
            current_failed = (
                self.camera_worker.camera_index if self.camera_worker else -1
            )
            alternatives = [idx for idx in available_cameras if idx != current_failed]

            if alternatives:
                next_cam = alternatives[0]
                self.error_widget.msg_label.setText(
                    f"Camera {current_failed} failed, "
                    f"but Camera {next_cam} is available."
                )
                self.error_widget.btn_switch.setText(f"Switch to Camera {next_cam}")
                self.error_widget.btn_switch.show()

                # Disconnect previous connection (if any) using the exact callable
                # we stored. Disconnecting anonymous lambdas is unreliable because
                # you cannot reference the original callable to disconnect it later.
                if self._switch_slot is not None:
                    try:
                        self.error_widget.btn_switch.clicked.disconnect(
                            self._switch_slot
                        )
                    except Exception:
                        # Ignore disconnect errors — safest behavior for UI cleanup.
                        pass
                    self._switch_slot = None
                    self._switch_btn_connected = False

                # Store the callable used for connection so we can disconnect it later.
                self._switch_slot = functools.partial(self.switch_camera, next_cam)
                self.error_widget.btn_switch.clicked.connect(self._switch_slot)
                self._switch_btn_connected = True
            else:
                self.error_widget.msg_label.setText(
                    "Camera detected but currently unavailable. Try restarting."
                )
        else:
            # Scenario B: No cameras
            self.error_widget.msg_label.setText("No working cameras found.")
            self.error_widget.btn_switch.hide()

    def switch_camera(self, index):
        """Switches to a specific camera index."""
        # Update combo box to reflect change
        idx = self.camera_combo.findData(index)
        if idx != -1:
            self.camera_combo.setCurrentIndex(idx)
            self.logger.info(f"User switched to Camera Index {index}")

        self.feed_stack.setCurrentIndex(0)
        self.start_camera()

    @Slot()
    def on_camera_stopped(self):
        """Resets UI when camera stops."""
        self._is_operation_pending = False
        self.btn_start.setEnabled(True)
        self.btn_start.setText("Start Camera")
        self.btn_stop.setEnabled(False)
        if self.available_cameras:
            self.camera_combo.setEnabled(True)

        # Only clear feed if we are not in error state (index 1)
        if self.feed_stack.currentIndex() == 0:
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
