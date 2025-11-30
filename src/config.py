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
PALETTE_SUCCESS = "#4E9F3D"  # Green
PALETTE_ERROR = "#D83A56"  # Red

# --- Reporting UI (Design 2: Smart Animated Buttons) ---
REPORT_CSS = f"""
.qr-button {{
    display: inline-flex;
    align_items: center;
    padding: 10px 20px;
    margin: 15px 10px 15px 0;
    font-size: 1rem;
    font-weight: 600;
    color: {PALETTE_TEXT};
    background-color: {PALETTE_ACCENT};
    border: none;
    border-radius: 6px;
    text-decoration: none;
    cursor: pointer;
    transition: all 0.3s ease;
    box-shadow: 0 4px 6px rgba(0,0,0,0.3);
}}

.qr-button:hover {{
    transform: translateY(-2px);
    box-shadow: 0 6px 8px rgba(0,0,0,0.4);
    background-color: {PALETTE_CONTAINER};
    color: white;
}}

/* --- State A: Clean (Thumbs Up) --- */
.log-btn-clean {{
    background-color: {PALETTE_CONTAINER};
    border-left: 5px solid {PALETTE_SUCCESS};
}}
.log-btn-clean:hover .icon {{
    animation: bounce 0.6s infinite alternate;
}}

/* --- State B: Error (Warning Triangle) --- */
.log-btn-error {{
    background-color: {PALETTE_CONTAINER};
    border-left: 5px solid {PALETTE_ERROR};
    color: {PALETTE_ERROR};
}}
.log-btn-error:hover .icon {{
    animation: shake 0.5s infinite;
}}

.icon {{
    margin-left: 8px;
    font-size: 1.2rem;
    display: inline-block;
}}

/* --- Animations --- */
@keyframes bounce {{
    0% {{ transform: translateY(0); }}
    100% {{ transform: translateY(-4px); }}
}}

@keyframes shake {{
    0% {{ transform: rotate(0deg); }}
    25% {{ transform: rotate(-10deg); }}
    50% {{ transform: rotate(10deg); }}
    75% {{ transform: rotate(-10deg); }}
    100% {{ transform: rotate(0deg); }}
}}
"""
