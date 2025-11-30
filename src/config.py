# src/config.py

"""
Configuration constants for the QR Studio application.
Centralizes all hardcoded values to ensure easy maintenance and consistency.
"""

import pathlib

import platformdirs

# --- Window Settings ---
WINDOW_TITLE = "QR Studio"
WINDOW_DEFAULT_WIDTH = 800
WINDOW_DEFAULT_HEIGHT = 600

# --- App Data Paths ---
APP_NAME = "QR-Studio"
USER_DATA_DIR = pathlib.Path(platformdirs.user_data_dir(APP_NAME))
LOG_DIR = USER_DATA_DIR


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

# --- Wi-Fi Encryption Settings ---
WIFI_ENC_NONE = "nopass"
WIFI_ENC_WPA = "WPA"
WIFI_ENC_WPA3 = "WPA3"

WIFI_ENCRYPTION_OPTS = {
    "WPA/WPA2": WIFI_ENC_WPA,
    "WPA3-Personal": WIFI_ENC_WPA3,
    "Not Encrypted": WIFI_ENC_NONE,
}

# --- QR Input Types ---
QR_TYPE_TEXT = "text"
QR_TYPE_WIFI = "wifi"
QR_TYPE_VCARD = "vcard"
QR_TYPE_EMAIL = "email"
QR_TYPE_PHONE = "phone"
QR_TYPE_SMS = "sms"

QR_TYPES = {
    "Text / URL": QR_TYPE_TEXT,
    "Wi-Fi Network": QR_TYPE_WIFI,
    "vCard (Contact)": QR_TYPE_VCARD,
    "E-mail": QR_TYPE_EMAIL,
    "Phone Number": QR_TYPE_PHONE,
    "SMS Message": QR_TYPE_SMS,
}

COUNTRY_CODES = [
    "NO (+47)",
    "US (+1)",
    "GB (+44)",
    "DE (+49)",
    "SE (+46)",
    "DK (+45)",
    "FR (+33)",
    "ES (+34)",
    "IT (+39)",
    "NL (+31)",
]

# --- Vision Settings ---
VISION_BBOX_COLOR = (0, 255, 0)  # Green
VISION_BBOX_THICKNESS = 3

# --- Reporting Settings ---
MAX_REPORT_HISTORY = 10
HELP_FILE_PATH = (
    pathlib.Path(__file__).parent.parent / ".resources" / "tooltip_error.html"
)

# --- Hardware Settings ---
DEFAULT_CAMERA_INDEX = 0
MAX_CAMERA_INDEX_CHECK = 5
CAMERA_DEFAULT_WIDTH = 640
CAMERA_DEFAULT_HEIGHT = 480
DIAGNOSTIC_LOG_FILENAME = "camera_diagnostic.log"

# --- Stability & Logging ---
LOG_FILENAME = "qr_studio.log"
WATCHDOG_TIMEOUT_MS = 2000  # Time without frames before warning
FPS_LOG_INTERVAL_S = 10  # Interval for FPS stats
MAX_RECONNECT_ATTEMPTS = 3
RECONNECT_DELAY_MS = 500
MAX_EMPTY_FRAMES = 5

# --- Report Palette (Strict) ---
PALETTE_BACKGROUND = "#222831"  # Deep Grey
PALETTE_CONTAINER = "#393E46"  # Lighter Grey
PALETTE_ACCENT = "#948979"  # Muted Earth/Bronze
PALETTE_TEXT = "#DFD0B8"  # Beige

# --- Reporting UI ---
BUTTON_CSS = f"""
.qr-button {{
    display: inline-block;
    padding: 10px 20px;
    margin: 15px 0;
    font-size: 1rem;
    font-weight: 600;
    color: {PALETTE_TEXT};
    background-color: {PALETTE_ACCENT};
    border: none;
    border-radius: 6px;
    text-decoration: none;
    text-align: center;
    cursor: pointer;
    transition: background-color 0.3s ease, transform 0.2s ease;
}}
.qr-button:hover {{
    background-color: {PALETTE_CONTAINER};
    color: {PALETTE_ACCENT};
    transform: translateY(-2px);
}}
.qr-button:active {{
    transform: translateY(0);
}}
"""
