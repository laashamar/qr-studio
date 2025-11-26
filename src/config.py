# src/config.py

"""
Configuration constants for the QR Studio application.
Centralizes all hardcoded values to ensure easy maintenance and consistency.
"""

# --- Window Settings ---
WINDOW_TITLE = "QR Studio"
WINDOW_DEFAULT_WIDTH = 800
WINDOW_DEFAULT_HEIGHT = 600

# --- QR Generator Settings ---
# Mapping for Segno error levels
QR_ERROR_LEVELS = {
    "L (Low)": "L",
    "M (Medium)": "M",
    "Q (Quartile)": "Q",
    "H (High)": "H",
}

# Default settings for the UI controls
DEFAULT_ERROR_LEVEL_INDEX = 1  # Corresponds to "M (Medium)"
QR_SCALE_MIN = 1
QR_SCALE_MAX = 50
QR_SCALE_DEFAULT = 10

QR_BORDER_MIN = 0
QR_BORDER_MAX = 20
QR_BORDER_DEFAULT = 4

# Colors
QR_COLOR_DARK = "black"
QR_COLOR_LIGHT = "white"

# --- File I/O Settings ---
DEFAULT_SAVE_FILENAME = "qr_code.svg"
FILE_DIALOG_FILTER = "SVG Image (*.svg);;PNG Image (*.png);;PDF Document (*.pdf)"

# --- Report Palette (Strict) ---
PALETTE_BACKGROUND = "#222831"  # Deep Grey
PALETTE_CONTAINER = "#393E46"  # Lighter Grey
PALETTE_ACCENT = "#948979"  # Muted Earth/Bronze
PALETTE_TEXT = "#DFD0B8"  # Beige
