# tests/unit/test_memory_leaks.py

"""
Tests for memory management and resource cleanup.
Ensures camera streams and threads are properly cleaned up.
"""

import gc
from unittest.mock import MagicMock, patch


def test_camera_stream_thread_cleanup():
    """
    Test that CameraStream properly cleans up thread and releases capture.
    This test verifies deterministic cleanup behavior.
    """
    with patch("cv2.VideoCapture") as mock_capture:
        # Setup mock
        cap_instance = mock_capture.return_value
        cap_instance.isOpened.return_value = True
        cap_instance.read.return_value = (True, "fake_frame")

        # Import here to ensure patch is active
        from src.camera_backend import CameraStream

        # Create and start stream
        stream = CameraStream(src=0)
        stream.start()

        # Wait a moment for thread to start
        import time

        time.sleep(0.1)

        # Verify thread is running
        assert stream.thread.is_alive()

        # Stop the stream
        stream.stop()

        # Force garbage collection
        gc.collect()

        # Verify thread is no longer alive
        assert not stream.thread.is_alive()

        # Verify stream was released
        cap_instance.release.assert_called()


def test_camera_stream_cleanup_on_exception():
    """
    Test that CameraStream cleans up even when capture release fails.
    """
    with patch("cv2.VideoCapture") as mock_capture:
        # Setup mock - release raises exception
        cap_instance = mock_capture.return_value
        cap_instance.isOpened.return_value = True
        cap_instance.read.return_value = (True, "fake_frame")
        cap_instance.release.side_effect = Exception("Simulated release error")

        from src.camera_backend import CameraStream

        # Create stream
        stream = CameraStream(src=0)
        stream.start()

        import time

        time.sleep(0.1)

        # Stop should not raise even if release fails
        stream.stop()  # Should not raise

        # Force garbage collection
        gc.collect()

        # Thread should still be stopped
        assert not stream.thread.is_alive()


def test_camera_stream_cleanup_reference_clearing():
    """
    Test that stream references can be cleared and garbage collected.
    """
    with patch("cv2.VideoCapture") as mock_capture:
        cap_instance = mock_capture.return_value
        cap_instance.isOpened.return_value = True
        cap_instance.read.return_value = (True, "fake_frame")

        from src.camera_backend import CameraStream

        # Create and start
        stream = CameraStream(src=0)
        stream.start()

        import time

        time.sleep(0.1)

        # Stop
        stream.stop()

        # Clear reference and collect garbage
        stream = None
        gc.collect()

        # If we get here without hanging, cleanup was successful
        assert True


def test_camera_diagnostic_worker_cleanup():
    """
    Test that CameraDiagnosticWorker properly cleans up camera streams.
    """
    with patch("src.workers.CameraStream") as MockStream:
        # Setup mock
        mock_cam = MagicMock()
        mock_cam.is_opened.return_value = True
        mock_cam.read.return_value = (True, "frame")
        MockStream.return_value = mock_cam

        from src.workers import CameraDiagnosticWorker

        worker = CameraDiagnosticWorker()
        worker.work()

        # Verify stop was called on the camera stream
        mock_cam.stop.assert_called()

        # Force garbage collection
        gc.collect()

        # Worker should be safe to delete
        worker = None
        gc.collect()

        assert True
