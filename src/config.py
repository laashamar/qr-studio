# src/config.py

"""Configuration constants for the QR Studio application.
Centralizes all hardcoded values to ensure easy maintenance and consistency.
"""

import pathlib
import sys  # Added for PyInstaller frozen check

import platformdirs

# --- Window Settings ---
WINDOW_TITLE = "QR Studio"
WINDOW_DEFAULT_WIDTH = 800
WINDOW_DEFAULT_HEIGHT = 600

# --- App Data Paths ---
APP_NAME = "QR-Studio"
USER_DATA_DIR = pathlib.Path(platformdirs.user_data_dir(APP_NAME))
LOG_DIR = USER_DATA_DIR
SAVE_DIR_PNG = USER_DATA_DIR / "png"
SAVE_DIR_SVG = USER_DATA_DIR / "svg"


# --- QR Generator Settings ---
# Mapping for Segno error levels with premium metadata
QR_ERROR_LEVELS = {
    "L (Low)": {"value": "L", "premium": False},
    "M (Medium)": {"value": "M", "premium": False},
    "Q (Quartile)": {"value": "Q", "premium": True},
    "H (High)": {"value": "H", "premium": True},
}

# Default settings for the UI controls
DEFAULT_ERROR_LEVEL_INDEX = 1  # Corresponds to "M (Medium)"
QR_SCALE_MIN = 1
QR_SCALE_MAX = 50
QR_SCALE_DEFAULT = 10

QR_BORDER_MIN = 0
QR_BORDER_MAX = 20
QR_BORDER_DEFAULT = 4


# --- File I/O Settings ---
DEFAULT_SAVE_FILENAME = "qr_code.svg"
FILE_DIALOG_FILTER = "SVG Image (*.svg);;PNG Image (*.png);;PDF Document (*.pdf)"
IMAGE_FILE_FILTER = "Images (*.png *.jpg *.jpeg *.bmp)"

# Output formats with premium metadata
OUTPUT_FORMATS = {
    "PNG": {"extension": "png", "premium": False},
    "SVG": {"extension": "svg", "premium": True},
}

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

# QR Types with premium metadata
QR_TYPES = {
    "Text / URL": {"id": QR_TYPE_TEXT, "premium": False},
    "Wi-Fi Network": {"id": QR_TYPE_WIFI, "premium": True},
    "vCard (Contact)": {"id": QR_TYPE_VCARD, "premium": True},
    "E-mail": {"id": QR_TYPE_EMAIL, "premium": False},
    "Phone Number": {"id": QR_TYPE_PHONE, "premium": False},
    "SMS Message": {"id": QR_TYPE_SMS, "premium": False},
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
# Moved to src.styles

# --- Reporting Settings ---
MAX_REPORT_HISTORY = 10


def get_base_path():
    """Returns the base path for resources, handling both development (script)
    and production (PyInstaller exe) environments.
    """
    if getattr(sys, "frozen", False):
        # Running as compiled PyInstaller exe (unpacked to temp sys._MEIPASS)
        return pathlib.Path(sys._MEIPASS)
    else:
        # Running as standard python script
        return pathlib.Path(__file__).parent.parent


# Define the base directory for resources
BASE_DIR = get_base_path()

# Update paths to use BASE_DIR
HELP_FILE_PATH = BASE_DIR / ".resources" / "tooltip_error.html"
HELP_FORMATS_FILE_PATH = BASE_DIR / ".resources" / "tooltip_formats.html"


# --- Hardware Settings ---
DEFAULT_CAMERA_INDEX = 0
MAX_CAMERA_INDEX_CHECK = 5
CAMERA_DEFAULT_WIDTH = 640
CAMERA_DEFAULT_HEIGHT = 480
DIAGNOSTIC_LOG_FILENAME = "camera_diagnostic.log"

# Centralized Backend Logic
import cv2  # noqa: E402

CAMERA_BACKEND = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY

# Error Messages
ERR_MSG_CAMERA_OPEN_FAILED = "Could not open camera"

# --- Stability & Logging ---
LOG_FILENAME = "qr_studio.log"
WATCHDOG_TIMEOUT_MS = 2000  # Time without frames before warning
WATCHDOG_TIMEOUT_S = WATCHDOG_TIMEOUT_MS / 1000.0
WATCHDOG_GRACE_PERIOD_S = 0.1

FPS_LOG_INTERVAL_S = 10  # Interval for FPS stats
MAX_RECONNECT_ATTEMPTS = 3
RECONNECT_DELAY_MS = 500
RECONNECT_DELAY_S = RECONNECT_DELAY_MS / 1000.0

MAX_EMPTY_FRAMES = 5
CAMERA_THREAD_JOIN_TIMEOUT_S = 3  # Timeout for joining camera thread on stop

# --- License & Premium Features ---
IS_PRO_VERSION = False  # Global state set by FeatureManager on activation
