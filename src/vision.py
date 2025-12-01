# src/vision.py

"""
Computer vision utilities for QR code detection and visualization.
Encapsulates OpenCV operations to ensure separation of concerns.
"""

from typing import Optional, Tuple

import cv2
import numpy as np

from src import styles


def detect_qr(frame: np.ndarray) -> Tuple[Optional[str], Optional[np.ndarray]]:
    """
    Detects and decodes a QR code from a given image frame.

    Args:
        frame: A numpy array representing the image (BGR).

    Returns:
        A tuple containing:
        - The decoded text (str) or None if nothing detected.
        - The bounding box coordinates (np.ndarray) or None.
    """
    # Instantiate detector on the fly (lightweight)
    detector = cv2.QRCodeDetector()

    # detectAndDecode returns (data, points, straight_qrcode)
    # OpenCV's behavior on failure is to return an empty string for data.
    data, bbox, _ = detector.detectAndDecode(frame)

    if data:
        return data, bbox

    return None, None


def draw_bounding_box(frame: np.ndarray, bbox: Optional[np.ndarray]) -> np.ndarray:
    """
    Draws a bounding box around a detected QR code.
    Returns a new image copy to avoid side effects on the input frame.

    Args:
        frame: The original image frame.
        bbox: The bounding box coordinates (or None).

    Returns:
        A new image frame with the bounding box drawn.
    """
    if bbox is None:
        return frame

    # Create a copy to maintain functional purity (no side effects on input)
    vis_frame = frame.copy()

    # bbox is typically float, convert to int for polylines
    points = bbox.astype(int)

    cv2.polylines(
        vis_frame,
        [points],
        isClosed=True,
        color=styles.VISION_BBOX_COLOR,
        thickness=styles.VISION_BBOX_THICKNESS,
    )

    return vis_frame
