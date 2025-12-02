# tests/unit/test_camera_memory.py
from unittest.mock import MagicMock, patch

from src.camera.stream import CameraStream  # UPDATED IMPORT


def test_camera_stream_cleanup_clears_frame():
    """Verify that stopping the stream clears the frame buffer."""
    with patch("cv2.VideoCapture") as MockCapture:
        # Setup mock
        mock_cap = MockCapture.return_value
        mock_cap.isOpened.return_value = True
        mock_cap.read.return_value = (True, MagicMock())  # Simulate valid frame

        # Start stream
        stream = CameraStream(src=0)
        stream.start()

        # Ensure we have a frame initially
        assert stream.frame is not None
        assert stream.grabbed is True

        # Stop stream
        stream.stop()

        # Verify cleanup
        assert stream.frame is None
        assert stream.grabbed is False

        # Verify release called
        mock_cap.release.assert_called()
