# tests/unit/test_vision.py

"""
Unit tests for the vision utility module.
Uses mocking to avoid dependencies on physical cameras or complex image generation.
"""

from unittest.mock import patch

import numpy as np
import pytest

from src import vision


@pytest.fixture
def mock_frame():
    """Creates a dummy black image frame."""
    return np.zeros((100, 100, 3), dtype=np.uint8)


def test_detect_qr_found(mock_frame):
    """Verify detect_qr returns data and bbox when OpenCV detects a code."""
    # Mock the internal cv2.QRCodeDetector
    with patch("cv2.QRCodeDetector") as MockDetector:
        instance = MockDetector.return_value
        # Setup mock return: (data, bbox, straight_qr)
        dummy_bbox = np.array([[[10, 10], [20, 10], [20, 20], [10, 20]]])
        instance.detectAndDecode.return_value = ("Test QR", dummy_bbox, None)

        data, bbox = vision.detect_qr(mock_frame)

        assert data == "Test QR"
        assert bbox is not None
        np.testing.assert_array_equal(bbox, dummy_bbox)


def test_detect_qr_none(mock_frame):
    """Verify detect_qr returns None/None when nothing is found."""
    with patch("cv2.QRCodeDetector") as MockDetector:
        instance = MockDetector.return_value
        # Empty string implies no detection in OpenCV API
        instance.detectAndDecode.return_value = ("", None, None)

        data, bbox = vision.detect_qr(mock_frame)

        assert data is None
        assert bbox is None


def test_draw_bounding_box_side_effects(mock_frame):
    """Ensure draw_bounding_box returns a copy and does not modify the original."""
    bbox = np.array([[[10, 10], [50, 10], [50, 50], [10, 50]]], dtype=np.float32)

    # Patch cv2.polylines to verify it gets called
    with patch("cv2.polylines") as mock_poly:
        result_frame = vision.draw_bounding_box(mock_frame, bbox)

        # Ensure the result is a distinct object
        assert result_frame is not mock_frame
        # Ensure polylines was called
        assert mock_poly.called


def test_draw_bounding_box_none(mock_frame):
    """Ensure passing None for bbox returns the original frame."""
    result = vision.draw_bounding_box(mock_frame, None)
    assert result is mock_frame
