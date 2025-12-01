# tests/unit/test_reader.py

"""
Unit tests for the Reader module (Camera and UI).
Mocks OpenCV to simulate video capture and QR detection without physical hardware.
"""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from PySide6.QtCore import Qt

from src.reader import CameraDetectorWorker, CameraWorker, ReaderTab


# Anchor: cv2-mock-fixture
@pytest.fixture
def mock_cv2():
    """
    Fixture to mock cv2 members globally for the test session.
    Returns the mocked cv2 module.
    """
    with patch("src.reader.cv2") as mock_cv:
        # Define constants needed for cvtColor
        mock_cv.COLOR_BGR2RGB = 4
        yield mock_cv


# Anchor: camera-worker-init
def test_camera_worker_initialization(mock_cv2):
    """
    Verify that CameraWorker initializes with the correct default state.
    """
    worker = CameraWorker(camera_index=1)
    assert worker.camera_index == 1
    assert worker.is_running is True
    assert worker.signals is not None


# Anchor: camera-worker-success
def test_camera_worker_run_success(qtbot, mock_cv2):
    """
    Test the main loop of CameraWorker.
    Simulates reading a frame and detecting a QR code.
    """
    # 1. Setup Mock for VideoCapture
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True

    # Create a dummy black frame (100x100 pixels, 3 channels) for capture
    dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)

    # Create a separate dummy frame for the RGB conversion result
    # This prevents aliasing issues and ensures QImage gets a clean C-contiguous array
    dummy_rgb = np.zeros((100, 100, 3), dtype=np.uint8)

    # IMPORTANT: Mock cvtColor to return the numpy array
    mock_cv2.cvtColor.return_value = dummy_rgb

    # Configure read() to return the frame once, then ensure loop exit logic
    # handled inside side_effect
    mock_cap.read.side_effect = [(True, dummy_frame), (False, None)]

    mock_cv2.VideoCapture.return_value = mock_cap

    # 2. Mock the vision module used by reader
    # We mock src.reader.vision so we don't rely on the real vision logic
    # or its internal cv2 usage.
    with patch("src.reader.vision") as mock_vision:
        # detect_qr returns (data, bbox)
        dummy_bbox = np.array([[[0, 0], [10, 0], [10, 10], [0, 10]]], dtype=np.float32)
        mock_vision.detect_qr.return_value = ("TEST_QR", dummy_bbox)

        # draw_bounding_box returns the frame (pass-through for test)
        mock_vision.draw_bounding_box.return_value = dummy_frame

        # 3. Instantiate Worker
        worker = CameraWorker(camera_index=0)

        # 4. Use qtbot to block and wait for signals
        # We expect 'code_detected' (string) and 'frame_captured' (QImage)
        # Raising timeout to 5000ms just to be safe on slower CI runners
        with qtbot.waitSignals(
            [worker.signals.code_detected, worker.signals.frame_captured], timeout=5000
        ) as blocker:
            worker.run()

        # 5. Assertions
        assert blocker.signal_triggered

        # Check signal payloads if accessible
        mock_cv2.VideoCapture.assert_called_with(0)
        mock_vision.detect_qr.assert_called()
        mock_cv2.cvtColor.assert_called()

        # Verify draw_bounding_box was called
        assert mock_vision.draw_bounding_box.called


# Anchor: camera-worker-open-failure
def test_camera_worker_camera_failure(qtbot, mock_cv2):
    """
    Test that CameraWorker emits an error signal if the camera cannot be opened.
    """
    # Simulate failed camera open
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = False
    mock_cv2.VideoCapture.return_value = mock_cap

    worker = CameraWorker()

    with qtbot.waitSignal(worker.signals.error, timeout=1000) as blocker:
        worker.run()

    error_payload = blocker.args[0]
    # Expecting tuple: (ExceptionType, ErrorMessage, Traceback/Context)
    assert "Could not open camera" in str(error_payload[1])


# Anchor: camera-worker-exception
def test_camera_worker_exception_handling(qtbot, mock_cv2):
    """
    Test that exceptions raised during the run loop are caught and emitted.
    """
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    # Raise an arbitrary exception during read
    mock_cap.read.side_effect = RuntimeError("Simulated Crash")
    mock_cv2.VideoCapture.return_value = mock_cap

    # Mock detector to avoid issues before read is called
    mock_cv2.QRCodeDetector.return_value = MagicMock()

    worker = CameraWorker()

    with qtbot.waitSignal(worker.signals.error, timeout=1000) as blocker:
        worker.run()

    # Verify RuntimeError was caught
    error_tuple = blocker.args[0]
    assert error_tuple[0] is RuntimeError
    assert "Simulated Crash" in str(error_tuple[1])


# Anchor: media-devices-discovery
@patch("src.reader.QMediaDevices")
def test_camera_detector_worker(MockMediaDevices, qtbot):
    """
    Test that CameraDetectorWorker uses QMediaDevices to find cameras.
    """
    # Setup Mocks
    mock_dev1 = MagicMock()
    mock_dev1.description.return_value = "Integrated Webcam"

    mock_dev2 = MagicMock()
    mock_dev2.description.return_value = "USB Video Device"

    # Return list of mocks
    MockMediaDevices.videoInputs.return_value = [mock_dev1, mock_dev2]

    worker = CameraDetectorWorker()

    with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
        worker.run()

    camera_list = blocker.args[0]

    # Verify Logic: index is inferred from list position
    # Note: PySide6 signals might convert tuples to lists, so we accept both
    # or check content
    expected_cameras = [
        ("Integrated Webcam (Camera 0)", 0),
        ("USB Video Device (Camera 1)", 1),
    ]

    # Helper to convert list-of-lists to list-of-tuples for comparison if needed
    camera_list_tuples = [tuple(item) for item in camera_list]
    assert len(camera_list) == 2
    assert camera_list_tuples == expected_cameras

    # Verify we called the Qt API, NOT OpenCV
    MockMediaDevices.videoInputs.assert_called_once()


# --- ReaderTab UI Tests ---
# IMPORTANT: For all ReaderTab tests, we MUST patch start_camera_detection.
# Otherwise, ReaderTab.__init__ will spawn a real CameraDetectorWorker thread
# which interacts with real cv2/hardware, causing race conditions and crashes
# (Heap Corruption 0xc0000374) when qtbot cleans up the widget.


# Anchor: reader-tab-init
def test_reader_tab_ui_initialization(qtbot):
    """
    Verify ReaderTab UI elements are initialized correctly.
    """
    # Patch start_camera_detection to prevent thread spawning
    with patch.object(ReaderTab, "start_camera_detection") as mock_start:
        # Patch SettingsManager to return no cameras
        with patch("src.reader.SettingsManager") as MockSettings:
            MockSettings.return_value.get_known_cameras.return_value = []

            widget = ReaderTab()
            qtbot.addWidget(widget)

            # Verify thread was NOT started (lazy loading)
            mock_start.assert_not_called()

            assert widget.lbl_feed.text() == "Camera Off"
            # Start button is enabled to allow manual detection trigger
            assert widget.btn_start.isEnabled() is True
            assert widget.btn_stop.isEnabled() is False
            assert widget.camera_worker is None
            # Combo box is present but showing initial text and disabled
            assert widget.camera_combo.currentText() == "Click Start to detect..."
            assert widget.camera_combo.isEnabled() is False


# Anchor: reader-tab-init-no-cache
def test_reader_tab_ui_initialization_no_cache(qtbot):
    """
    Verify ReaderTab UI initialization when settings are empty.
    """
    with patch("src.reader.SettingsManager") as MockSettings:
        # Mock empty cache
        MockSettings.return_value.get_known_cameras.return_value = []

        # Patch threadpool to be safe
        with patch("PySide6.QtCore.QThreadPool.start"):
            widget = ReaderTab()
            qtbot.addWidget(widget)

            # Should not have autoscan text, but prompt to click start
            assert widget.camera_combo.currentText() == "Click Start to detect..."
            assert widget.btn_start.isEnabled() is True  # Enabled so user can click it
            assert widget.camera_combo.isEnabled() is False


def mock_detector_worker_start(widget):
    """Mocks the camera detection result needed for UI tests."""
    camera_list = [
        ("Camera 0 (Built-in)", 0),
        ("External Camera", 1),
    ]
    widget.handle_camera_detection(camera_list)


# Anchor: reader-tab-start-stop-threadpool
@patch.object(
    ReaderTab,
    "start_camera_detection",
    side_effect=mock_detector_worker_start,
    autospec=True,
)
def test_reader_tab_start_stop_logic(mock_start_detection, qtbot, mock_cv2):
    """
    Test the interaction between UI buttons and the worker lifecycle
    with camera selection.
    """
    # Note: mocking start_camera_detection handles the Detector thread.
    # We ALSO need to ensure the CameraWorker thread (from btn_start) is safe.
    # The simplest way is to mock QThreadPool.start within the test.

    # Mock SettingsManager to return cameras so initialization triggers detection
    with patch("src.reader.SettingsManager") as MockSettings:
        MockSettings.return_value.get_known_cameras.return_value = [
            ("Camera 0 (Built-in)", 0),
            ("External Camera", 1),
        ]
        MockSettings.return_value.get_last_used_camera_index.return_value = 0

        widget = ReaderTab()
        qtbot.addWidget(widget)

    # 1. Verify initial state after detection is mocked to be complete
    assert widget.camera_combo.count() == 2
    assert widget.camera_combo.currentText() == "Camera 0 (Built-in)"
    assert widget.camera_combo.currentData() == 0
    assert widget.camera_combo.isEnabled() is True
    assert widget.btn_start.isEnabled() is True
    assert widget.btn_stop.isEnabled() is False

    # Mock the QThreadPool.start method to avoid real thread execution for CameraWorker
    with patch.object(widget.threadpool, "start") as mock_thread_start:
        # 2. Click Start (select Camera 1 / index 1)
        widget.camera_combo.setCurrentIndex(1)
        qtbot.mouseClick(widget.btn_start, Qt.MouseButton.LeftButton)

        # Assertions after start
        mock_thread_start.assert_called_once()
        # Verify CameraWorker was instantiated with the selected index
        assert widget.camera_worker.camera_index == 1
        assert widget.btn_start.isEnabled() is False
        assert widget.btn_stop.isEnabled() is True
        assert widget.camera_combo.isEnabled() is False
        assert "Starting External Camera..." in widget.lbl_feed.text()

        # 3. Click Stop
        # Manually trigger the finished flow since thread is mocked
        widget.on_camera_stopped()

        # Assertions after stop
        assert widget.btn_start.isEnabled() is True
        assert widget.btn_stop.isEnabled() is False
        assert widget.camera_combo.isEnabled() is True  # Re-enabled
        assert widget.lbl_feed.text() == "Camera Off"


# Anchor: reader-tab-handle-detection
def test_reader_tab_handle_detection(qtbot):
    """
    Test that text updates and clipboard button enables when code is detected.
    """
    # Prevent auto-start of detector thread
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)

        assert widget.btn_copy.isEnabled() is False
        assert widget.txt_result.toPlainText() == ""

        # Simulate signal emission
        test_code = "https://example.com"
        widget.handle_detection(test_code)

        assert widget.txt_result.toPlainText() == test_code
        assert widget.btn_copy.isEnabled() is True

        # Ensure duplicate signals don't reset or flicker
        widget.handle_detection(test_code)
        assert widget.txt_result.toPlainText() == test_code


# Anchor: reader-tab-handle-error
def test_reader_tab_handle_error(qtbot):
    """
    Test error handling popup logic.
    """
    # Prevent auto-start of detector thread
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)

        # Mock QMessageBox.critical to verify call without showing window
        # Note: If we didn't patch start_camera_detection, the real thread
        # might try to emit signals or use cv2, causing crashes during teardown.
        with patch("PySide6.QtWidgets.QMessageBox.critical"):
            # Also patch stop_camera because handle_error calls it
            with patch.object(widget, "stop_camera") as mock_stop:
                error_info = (RuntimeError, "Camera Fail", "Traceback...")
                widget.handle_error(error_info)

                # The widget switches to the error stack page
                assert widget.feed_stack.currentIndex() == 1
                assert "Camera Fail" in widget.error_widget.msg_label.text()

                # Verify stop was called
                mock_stop.assert_called_once()


# Anchor: reader-tab-clipboard
def test_reader_tab_copy_clipboard(qtbot):
    """
    Test that the clipboard method copies the correct text.
    """
    # Prevent auto-start of detector thread to avoid Heap Corruption
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)

        # Set some text
        widget.txt_result.setText("Secret Data")

        # Mock clipboard
        mock_clipboard = MagicMock()
        with patch(
            "PySide6.QtGui.QGuiApplication.clipboard", return_value=mock_clipboard
        ):
            widget.copy_to_clipboard()
            mock_clipboard.setText.assert_called_with("Secret Data")


# Anchor: reader-tab-diagnostics
def test_reader_tab_run_diagnostics(qtbot):
    """
    Test that run_diagnostics updates UI and starts the worker.
    """
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)
        widget.show()
        widget.feed_stack.setCurrentIndex(1)

        # Patch the worker class to avoid real instantiation (and real cv2 usage)
        with patch("src.reader.CameraDiagnosticWorker") as MockWorkerClass:
            mock_worker_instance = MockWorkerClass.return_value
            # Mock the signals.result.connect behavior
            mock_worker_instance.signals.result = MagicMock()

            with patch.object(widget.threadpool, "start") as mock_start:
                widget.run_diagnostics()

                # Verify UI updates
                assert widget.error_widget.spinner.isVisible() is True
                assert widget.error_widget.btn_diagnose.isVisible() is False
                assert "Scanning" in widget.error_widget.msg_label.text()

                # Verify worker started
                mock_start.assert_called_once()
                # Verify we started the MOCK worker
                mock_start.assert_called_with(mock_worker_instance)


# Anchor: reader-tab-diagnostic-success
def test_reader_tab_handle_diagnostic_result_success(qtbot):
    """
    Test handling a diagnostic report with available cameras.
    """
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)
        widget.show()
        widget.feed_stack.setCurrentIndex(1)

        # Simulate a failed camera (index 0)
        widget.camera_worker = MagicMock()
        widget.camera_worker.camera_index = 0

        # Report says Camera 1 is available
        report = {
            0: {"available": False},
            1: {"available": True, "resolution": (640, 480)},
        }

        widget.handle_diagnostic_result(report)

        # Verify UI updates
        assert widget.error_widget.spinner.isVisible() is False
        assert widget.error_widget.btn_diagnose.isVisible() is True
        assert widget.error_widget.btn_switch.isVisible() is True
        assert "Switch to Camera 1" in widget.error_widget.btn_switch.text()
        assert "Camera 1 is available" in widget.error_widget.msg_label.text()


# Anchor: reader-tab-diagnostic-failure
def test_reader_tab_handle_diagnostic_result_failure(qtbot):
    """
    Test handling a diagnostic report with NO available cameras.
    """
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)
        widget.show()
        widget.feed_stack.setCurrentIndex(1)

        report = {0: {"available": False}, 1: {"available": False}}

        widget.handle_diagnostic_result(report)

        # Verify UI updates
        assert widget.error_widget.spinner.isVisible() is False
        assert widget.error_widget.btn_diagnose.isVisible() is True
        assert widget.error_widget.btn_switch.isVisible() is False
        assert "No working cameras found" in widget.error_widget.msg_label.text()


# Anchor: reader-tab-switch-camera
def test_reader_tab_switch_camera(qtbot):
    """
    Test switching the camera via the diagnostic result action.
    """
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)

        # Pre-populate combo with data to allow finding index
        widget.camera_combo.addItem("Cam 0", 0)
        widget.camera_combo.addItem("Cam 1", 1)

        with patch.object(widget, "start_camera") as mock_start:
            widget.switch_camera(1)

            # Verify combo selection changed
            assert widget.camera_combo.currentData() == 1

            # Verify feed stack switched back to video
            assert widget.feed_stack.currentIndex() == 0

            # Verify camera start requested
            mock_start.assert_called_once()
