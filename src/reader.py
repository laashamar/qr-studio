# src/reader.py

"""
Reader Module for QR Studio.
Handles camera access, video streaming, and QR code detection.
"""

import functools

import cv2
from PySide6.QtCore import Qt, QThreadPool, Signal, Slot
from PySide6.QtGui import QGuiApplication, QImage, QPixmap
from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QStyle,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src import config, styles, vision
from src.core import BaseWorkerSignals, SafeRunnable
from src.logging_service import QRLogger
from src.settings import SettingsManager
from src.workers import CameraDiagnosticWorker


class CameraWorkerSignals(BaseWorkerSignals):
    """
    Defines the signals available from the CameraWorker.
    """

    frame_captured = Signal(QImage)
    code_detected = Signal(str)


class CameraWorker(SafeRunnable):
    """
    Worker thread for handling camera capture and QR detection.
    Runs in a background thread to avoid blocking the UI.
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
        """
        self.is_running = False


class CameraDetectorWorkerSignals(BaseWorkerSignals):
    """
    Signals for the CameraDetectorWorker.
    """

    result = Signal(list)


class CameraDetectorWorker(SafeRunnable):
    """
    Worker thread to enumerate available cameras using Qt Multimedia.
    This provides actual device names and avoids triggering the camera hardware light.
    """

    def __init__(self):
        super().__init__()
        self.signals = CameraDetectorWorkerSignals()
        self.logger = QRLogger()

    def work(self):
        """
        Queries the OS for video input devices via QMediaDevices.
        Returns a list of (display_name, index) for available cameras.
        """
        self.logger.info("[DEVICE PROBE] Requesting camera list from OS via Qt...")
        available_cameras = []

        try:
            # QMediaDevices.videoInputs() returns a list of QCameraDevice objects
            # independent of active hardware connection.
            cameras = QMediaDevices.videoInputs()

            for i, camera_device in enumerate(cameras):
                # .description() gives the friendly OS name (e.g. "Logitech Brio")
                description = camera_device.description()

                # We construct a display string with the name and index.
                # Assumption: Qt list order corresponds to OpenCV indices (0, 1, 2...).
                # This is standard behavior on Windows/Linux.
                display_name = f"{description} (Camera {i})"

                available_cameras.append((display_name, i))

        except Exception as e:
            self.logger.error(f"Error listing cameras via Qt: {e}")
            # Even if empty, we emit the list so the UI can handle the
            # 'No cameras' state

        # Log the result
        self.logger.info(
            f"[DEVICE PROBE] Found {len(available_cameras)} devices: "
            f"{available_cameras}"
        )
        self.signals.result.emit(available_cameras)


class CameraErrorWidget(QWidget):
    """
    Overlay widget to display camera errors and diagnostic controls.
    """

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        # Style the container
        self.setStyleSheet(
            f"background-color: {styles.PALETTE_CONTAINER}; border-radius: 8px;"
        )

        # Icon
        self.icon_label = QLabel()
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxCritical)
        self.icon_label.setPixmap(icon.pixmap(64, 64))
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)

        # Error Message
        self.msg_label = QLabel("Camera Error")
        self.msg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.msg_label.setStyleSheet(
            f"color: {styles.PALETTE_TEXT}; font-size: 16px; "
            f"font-weight: bold; padding: 10px;"
        )
        self.msg_label.setWordWrap(True)
        layout.addWidget(self.msg_label)

        # Spinner (Indeterminate)
        self.spinner = QProgressBar()
        self.spinner.setRange(0, 0)  # Indeterminate
        self.spinner.setTextVisible(False)
        self.spinner.setFixedWidth(200)
        self.spinner.setStyleSheet(
            f"QProgressBar {{ border: 1px solid {styles.PALETTE_ACCENT}; "
            f"border-radius: 4px; background: {styles.PALETTE_BACKGROUND}; }}"
            f"QProgressBar::chunk {{ background-color: {styles.PALETTE_ACCENT}; }}"
        )
        self.spinner.hide()
        layout.addWidget(self.spinner, alignment=Qt.AlignmentFlag.AlignCenter)

        # Buttons Layout
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(10)

        # Diagnose Button
        self.btn_diagnose = QPushButton("Run Diagnostics")
        self.btn_diagnose.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_diagnose.setStyleSheet(styles.BUTTON_CSS)
        btn_layout.addWidget(self.btn_diagnose)

        # Switch Camera Button
        self.btn_switch = QPushButton("Switch Camera")
        self.btn_switch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_switch.setStyleSheet(styles.BUTTON_CSS)
        self.btn_switch.hide()
        btn_layout.addWidget(self.btn_switch)

        layout.addLayout(btn_layout)


class ReaderTab(QWidget):
    """
    UI for the QR Reader.
    Displays the camera feed and detected QR content.
    """

    def __init__(self):
        super().__init__()
        self.threadpool = QThreadPool()
        self.camera_worker = None
        self.available_cameras = []  # Stores (display_name, index)
        self.logger = QRLogger()
        self.settings = SettingsManager()
        self.pending_start = False  # Flag to auto-start after detection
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
            self.camera_combo.addItem("Click Start to detect...")
            self.camera_combo.setEnabled(False)
            self.btn_start.setEnabled(True)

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
        self.lbl_feed.setMinimumSize(400, 300)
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

        self.btn_start = QPushButton("Start Camera")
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
        detector = CameraDetectorWorker()
        detector.signals.result.connect(self.handle_camera_detection)
        detector.signals.error.connect(self.handle_error)
        self.threadpool.start(detector)

    @Slot(list)
    def handle_camera_detection(self, camera_list: list):
        """Populates the camera selection dropdown and persists results."""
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

            self.start_camera()
        else:
            self.lbl_feed.setText("Ready to start camera.")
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
            self.pending_start = True  # Queue the start action
            self.start_camera_detection()
            return

        if self.camera_worker is not None:
            return

        # Get the selected camera index from the combo box data
        selected_index = self.camera_combo.currentData()
        if selected_index is None:
            # Fallback if combo is empty/invalid state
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
        _, value, _ = error_info
        self.stop_camera()

        err_str = str(value)

        # Auto-Recovery: If camera open failed, it might be a stale cache.
        # "Could not open camera" is the specific message from CameraWorker.
        if "Could not open camera" in err_str:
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
        self.btn_start.setEnabled(True)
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
