# tests/unit/test_reader_tab.py

"""
Unit tests for ReaderTab UI coordination.
Tests UI interactions, state management, and worker orchestration.
"""

from unittest.mock import MagicMock, patch

from PySide6.QtCore import Qt

from src.reader_tab import ReaderTab

# --- ReaderTab UI Tests ---
# IMPORTANT: For all ReaderTab tests, we MUST patch start_camera_detection.
# Otherwise, ReaderTab.__init__ will spawn a real CameraDetectorWorker thread
# which interacts with real hardware, causing race conditions and crashes
# (Heap Corruption 0xc0000374) when qtbot cleans up the widget.


# Anchor: reader-tab-init
def test_reader_tab_ui_initialization(qtbot):
    """
    Verify ReaderTab UI elements are initialized correctly.
    """
    # Patch start_camera_detection to prevent thread spawning
    with patch.object(ReaderTab, "start_camera_detection") as mock_start:
        # Patch SettingsManager to return no cameras
        with patch("src.reader_tab.SettingsManager") as MockSettings:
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
            assert widget.camera_combo.currentText() == "Click Scan to detect..."
            assert widget.camera_combo.isEnabled() is False
            assert widget.btn_start.text() == "Scan for cameras"


# Anchor: reader-tab-init-no-cache
def test_reader_tab_ui_initialization_no_cache(qtbot):
    """
    Verify ReaderTab UI initialization when settings are empty.
    """
    with patch("src.reader_tab.SettingsManager") as MockSettings:
        # Mock empty cache
        MockSettings.return_value.get_known_cameras.return_value = []

        # Patch threadpool to be safe
        with patch("PySide6.QtCore.QThreadPool.start"):
            widget = ReaderTab()
            qtbot.addWidget(widget)

            # Should not have autoscan text, but prompt to click start
            assert widget.camera_combo.currentText() == "Click Scan to detect..."
            assert widget.btn_start.isEnabled() is True  # Enabled so user can click it
            assert widget.camera_combo.isEnabled() is False
            assert widget.btn_start.text() == "Scan for cameras"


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
def test_reader_tab_start_stop_logic(mock_start_detection, qtbot):
    """
    Test the interaction between UI buttons and the worker lifecycle
    with camera selection.
    """
    # Note: mocking start_camera_detection handles the Detector thread.
    # We ALSO need to ensure the CameraWorker thread (from btn_start) is safe.
    # The simplest way is to mock QThreadPool.start within the test.

    # Mock SettingsManager to return cameras so initialization triggers detection
    with patch("src.reader_tab.SettingsManager") as MockSettings:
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
    assert (
        widget.btn_start.text() == "Start Camera"
    )  # Changed from "Scan" after detection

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
        assert widget.btn_start.text() == "Start Camera"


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
        with patch("src.reader_tab.CameraDiagnosticWorker") as MockWorkerClass:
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


def test_reader_tab_start_camera_already_running(qtbot):
    """Test that start_camera returns early if worker exists."""
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)

        # Simulate running worker
        widget.camera_worker = MagicMock()
        widget.available_cameras = [("Cam 0", 0)]

        with patch.object(widget.threadpool, "start") as mock_start:
            widget.start_camera()
            mock_start.assert_not_called()


def test_reader_tab_handle_error_auto_recovery(qtbot):
    """Test that 'Could not open camera' triggers re-scan."""
    with patch.object(ReaderTab, "start_camera_detection") as mock_detect:
        widget = ReaderTab()
        qtbot.addWidget(widget)

        # Patch stop_camera to avoid side effects
        with patch.object(widget, "stop_camera"):
            error_info = (Exception, "Could not open camera", "trace")
            widget.handle_error(error_info)

            # Should trigger detection
            mock_detect.assert_called_once()
            assert "Camera missing" in widget.lbl_feed.text()


def test_reader_tab_handle_diagnostic_result_no_alternatives(qtbot):
    """Test behavior when cameras exist but none are valid alternatives."""
    with patch.object(ReaderTab, "start_camera_detection"):
        widget = ReaderTab()
        qtbot.addWidget(widget)
        widget.feed_stack.setCurrentIndex(1)

        # Current failed camera is 0
        widget.camera_worker = MagicMock()
        widget.camera_worker.camera_index = 0

        # Report says only Camera 0 is available (weird case, but possible if glitch)
        # or maybe Camera 0 is available but it just failed for us.
        report = {0: {"available": True}}

        widget.handle_diagnostic_result(report)

        # Should show "Try restarting" message, not switch button
        assert "Try restarting" in widget.error_widget.msg_label.text()
        assert widget.error_widget.btn_switch.isVisible() is False
