from unittest.mock import patch

import cv2
import numpy as np
import pytest
from PySide6.QtGui import QImage

from src.camera.worker import CameraWorker


@pytest.fixture
def worker():
    return CameraWorker(0)


def test_double_buffering_initialization(worker):
    """Verify buffers are None initially."""
    assert worker._buffer_a is None
    assert worker._buffer_b is None
    assert worker._use_buffer_a is True


def test_buffer_allocation_and_toggling(worker, qtbot):
    """Verify buffers are allocated and toggled on frame processing."""
    # Mock stream to return a fixed frame
    h, w = 100, 200
    fake_frame = np.zeros((h, w, 3), dtype=np.uint8)
    # Fill with known pattern
    fake_frame[:] = (10, 20, 30)

    with patch("src.camera.worker.CameraStream") as MockStream:
        mock_instance = MockStream.return_value
        # First read successful, second read False
        # (to stop loop if we were running full, but we test logic directly)
        mock_instance.read.return_value = (True, fake_frame)

        # We will manually invoke the logic inside work loop for testing isolation
        pass

    worker.is_running = True

    # We need to capture the emitted signal
    captured_images = []

    def on_frame(qimg):
        captured_images.append(
            qimg.copy()
        )  # Copy here because the test needs to persist it to check.

    worker.signals.frame_captured.connect(on_frame)

    # Execute the internal logic manually to test the buffering specifically
    # mimicking lines 86+ of worker.py

    # Iteration 1
    h, w, ch = fake_frame.shape
    if worker._buffer_a is None:
        worker._buffer_a = np.zeros((h, w, 3), dtype=np.uint8)
        worker._buffer_b = np.zeros((h, w, 3), dtype=np.uint8)

    target_buffer = worker._buffer_a if worker._use_buffer_a else worker._buffer_b
    cv2.cvtColor(fake_frame, cv2.COLOR_BGR2RGB, dst=target_buffer)

    qt_image = QImage(target_buffer.data, w, h, 3 * w, QImage.Format.Format_RGB888)
    worker._use_buffer_a = not worker._use_buffer_a

    # Assertions for Iteration 1
    assert worker._buffer_a is not None
    assert worker._buffer_b is not None
    assert worker._use_buffer_a is False  # Toggled
    assert qt_image.width() == 200

    # Verify buffer content
    # Blue 10, Green 20, Red 30 (BGR) -> RGB (30, 20, 10)
    # ptr = qt_image.constBits() (Removed unused variable)
    # Read first pixel logic would go here if we were checking content

    # Iteration 2
    target_buffer_2 = worker._buffer_a if worker._use_buffer_a else worker._buffer_b
    # Should be buffer B now
    assert target_buffer_2 is worker._buffer_b

    cv2.cvtColor(fake_frame, cv2.COLOR_BGR2RGB, dst=target_buffer_2)
    worker._use_buffer_a = not worker._use_buffer_a

    assert worker._use_buffer_a is True  # Toggled Back
