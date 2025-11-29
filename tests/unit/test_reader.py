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


def test_camera_worker_initialization(mock_cv2):
    """
    Verify that CameraWorker initializes with the correct default state.
    """
    worker = CameraWorker(camera_index=1)
    assert worker.camera_index == 1
    assert worker.is_running is True
    assert worker.signals is not None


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


@patch("src.reader.config.MAX_CAMERA_INDEX_CHECK", 5)
def test_camera_detector_worker(qtbot, mock_cv2):
    """
    Test that CameraDetectorWorker correctly probes indices and reports available
    cameras. Simulates cameras at indices 0 and 2.
    """
    # Mock cv2.VideoCapture to simulate which indices successfully open
    mock_caps = {}
    mock_cv2.CAP_DSHOW = 700  # Mock backend flag

    def mock_video_capture(index, api=None):
        mock_cap = MagicMock()

        # Simulate successful open for indices 0 and 2
        if index == 0:
            mock_cap.isOpened.return_value = True
        elif index == 2:
            mock_cap.isOpened.return_value = True
        else:
            mock_cap.isOpened.return_value = False

        mock_caps[index] = mock_cap
        return mock_cap

    mock_cv2.VideoCapture.side_effect = mock_video_capture

    worker = CameraDetectorWorker()

    with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
        worker.run()

    # The result signal emits a list of (name, index) tuples
    camera_list = blocker.args[0]

    expected_cameras = [
        ["Camera 0 (Default / Built-in)", 0],
        ["Camera 2", 2],
    ]

    assert len(camera_list) == 2
    assert camera_list == expected_cameras

    # Verify that mock objects were released
    assert mock_caps[0].release.called
    assert mock_caps[2].release.called


def test_reader_tab_ui_initialization(qtbot):
    """
    Verify ReaderTab UI elements are initialized correctly.
    """
    # Patch ThreadPool to prevent accidental execution if logic leaks
    with patch("PySide6.QtCore.QThreadPool.start"):
        widget = ReaderTab()
        qtbot.addWidget(widget)

        assert widget.lbl_feed.text() == "Camera Off"
        # Start button is disabled initially, waiting for detection
        assert widget.btn_start.isEnabled() is False
        assert widget.btn_stop.isEnabled() is False
        assert widget.camera_worker is None
        # Combo box is present but showing initial text and disabled
        assert widget.camera_combo.currentText() == "Searching for cameras..."
        assert widget.camera_combo.isEnabled() is False


def mock_detector_worker_start(widget):
    """Mocks the camera detection result needed for UI tests."""
    camera_list = [
        ("Camera 0 (Built-in)", 0),
        ("External Camera", 1),
    ]
    widget.handle_camera_detection(camera_list)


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
    widget = ReaderTab()
    qtbot.addWidget(widget)

    # After mocking, the detection is simulated to run synchronously
    # via handle_camera_detection
    mock_start_detection.assert_called_once()

    # 1. Verify initial state after detection is mocked to be complete
    assert widget.camera_combo.count() == 2
    assert widget.camera_combo.currentText() == "Camera 0 (Built-in)"
    assert widget.camera_combo.currentData() == 0
    assert widget.camera_combo.isEnabled() is True
    assert widget.btn_start.isEnabled() is True
    assert widget.btn_stop.isEnabled() is False

    # Mock the QThreadPool.start method to avoid threading issues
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


def test_reader_tab_handle_detection(qtbot):
    """
    Test that text updates and clipboard button enables when code is detected.
    """
    widget = ReaderTab()
    qtbot.addWidget(widget)

    assert widget.btn_copy.isEnabled() is False
    assert widget.txt_result.toPlainText() == ""

    # Simulate signal emission
    test_code = "https://example.com"
    widget.handle_detection(test_code)

    assert widget.txt_result.toPlainText() == test_code
    assert widget.btn_copy.isEnabled() is True

    # Ensure duplicate signals don't reset or flicker (logic check)
    widget.handle_detection(test_code)
    assert widget.txt_result.toPlainText() == test_code


def test_reader_tab_handle_error(qtbot):
    """
    Test error handling popup logic (mocking QMessageBox to prevent blocking).
    """
    widget = ReaderTab()
    qtbot.addWidget(widget)

    # Mock QMessageBox.critical to verify call without showing window
    with patch("PySide6.QtWidgets.QMessageBox.critical") as mock_msg:
        # Simulate worker error
        error_info = (RuntimeError, "Camera Fail", "Traceback...")

        # Also patch stop_camera because handle_error calls it
        with patch.object(widget, "stop_camera") as mock_stop:
            widget.handle_error(error_info)

            mock_msg.assert_called_once()
            assert "Camera Fail" in str(mock_msg.call_args)
            mock_stop.assert_called_once()


def test_reader_tab_copy_clipboard(qtbot):
    """
    Test that the clipboard method copies the correct text.
    """
    widget = ReaderTab()
    qtbot.addWidget(widget)

    # Set some text
    widget.txt_result.setText("Secret Data")

    # Mock clipboard
    mock_clipboard = MagicMock()
    with patch("PySide6.QtGui.QGuiApplication.clipboard", return_value=mock_clipboard):
        widget.copy_to_clipboard()
        mock_clipboard.setText.assert_called_with("Secret Data")
