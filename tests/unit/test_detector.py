# tests/unit/test_detector.py

"""
Unit tests for CameraDetectorWorker.
Tests camera device discovery using Qt Multimedia API.
"""

from unittest.mock import MagicMock, patch

from src.camera.detector import CameraDetectorWorker


# Anchor: media-devices-discovery
@patch("src.camera.detector.QMediaDevices")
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


# Anchor: detector-empty-result
@patch("src.camera.detector.QMediaDevices")
def test_camera_detector_no_cameras(MockMediaDevices, qtbot):
    """
    Test that CameraDetectorWorker handles zero cameras gracefully.
    """
    # No cameras found
    MockMediaDevices.videoInputs.return_value = []

    worker = CameraDetectorWorker()

    with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
        worker.run()

    camera_list = blocker.args[0]
    assert camera_list == []


# Anchor: detector-error-handling
@patch("src.camera.detector.QMediaDevices")
def test_camera_detector_exception_handling(MockMediaDevices, qtbot):
    """
    Test that CameraDetectorWorker handles exceptions during enumeration.
    """
    # Simulate exception during device query
    MockMediaDevices.videoInputs.side_effect = RuntimeError("Device API failed")

    worker = CameraDetectorWorker()

    # Worker should emit result (empty list) even on error
    with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
        worker.run()

    camera_list = blocker.args[0]
    assert camera_list == []
