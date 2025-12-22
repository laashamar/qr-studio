from unittest.mock import Mock, patch

import pytest

from src.reader_tab import ReaderTab


@pytest.fixture
def mock_threadpool():
    with patch("src.reader_tab.QThreadPool") as mock:
        yield mock


@pytest.fixture
def reader_tab(qtbot, mock_threadpool):
    tab = ReaderTab()
    qtbot.addWidget(tab)
    return tab


def test_start_camera_concurrency(reader_tab):
    """Verify that start_camera respects the busy flag."""
    # Setup: Allow camera start
    reader_tab.available_cameras = [("Test Cam", 0)]
    reader_tab.camera_combo.addItem("Test Cam", 0)
    reader_tab.camera_combo.setCurrentIndex(0)

    # Mock threadpool start to count calls
    reader_tab.threadpool.start = Mock()

    # FORCE CameraWorker path: ensure currentData returns a valid index (0)
    # This prevents fallback to CameraDetectorWorker
    reader_tab.camera_combo.currentData = Mock(return_value=0)

    # 1. First call - Should succeed
    reader_tab.start_camera()
    assert reader_tab._is_operation_pending is True
    assert reader_tab.threadpool.start.call_count == 1
    # Verify it started a CameraWorker, not detection
    args = reader_tab.threadpool.start.call_args[0][0]
    assert args.__class__.__name__ == "CameraWorker"

    # 2. Second call - Should be blocked
    reader_tab.start_camera()
    assert reader_tab.threadpool.start.call_count == 1  # Count should NOT increase

    # 3. Simulate finish
    reader_tab.on_camera_stopped()
    # Manually clear worker to simulate "stopped" state as stop_camera() would
    reader_tab.camera_worker = None
    assert reader_tab._is_operation_pending is False

    # 4. Third call - Should succeed again
    reader_tab.start_camera()
    assert reader_tab.threadpool.start.call_count == 2


def test_start_detection_concurrency(reader_tab):
    """Verify that start_camera_detection respects the busy flag."""
    reader_tab.threadpool.start = Mock()

    # 1. First call
    reader_tab.start_camera_detection()
    assert reader_tab._is_operation_pending is True
    assert reader_tab.threadpool.start.call_count == 1

    # 2. Second call - Blocked
    reader_tab.start_camera_detection()
    assert reader_tab.threadpool.start.call_count == 1

    # 3. Reset via handler
    reader_tab.handle_camera_detection([])
    assert reader_tab._is_operation_pending is False
