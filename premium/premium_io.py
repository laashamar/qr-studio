# .premium/premium_io.py
"""
Premium I/O handlers for saving QR codes.
Handles SVG export and other premium file formats.
"""

import segno

from src import styles


def save_svg(qr_object: segno.QRCode, file_path: str, scale: int, border: int):
    """
    Save the QR code as an SVG file.

    Args:
        qr_object: The Segno QRCode instance
        file_path: Destination path
        scale: Scale factor
        border: Quiet zone size
    """
    qr_object.save(
        file_path,
        kind="svg",
        scale=scale,
        border=border,
        dark=styles.QR_COLOR_DARK,
        light=styles.QR_COLOR_LIGHT,
    )


def get_format_handler(fmt: str):
    """
    Retrieve the handler function for a specific file format.

    Args:
        fmt: File extension/format (e.g., "svg")

    Returns:
        Callable handler or None if not supported
    """
    if fmt.lower() == "svg":
        return save_svg
    return None
