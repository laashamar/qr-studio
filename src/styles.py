# src/styles.py

"""
Centralized style definitions for the QR Studio application.
Contains CSS strings, color palettes, and other visual constants.
"""

# --- Vision Settings ---
VISION_BBOX_COLOR = (0, 255, 0)  # Green
VISION_BBOX_THICKNESS = 3

# --- Colors ---
QR_COLOR_DARK = "black"
QR_COLOR_LIGHT = "white"

# --- Report Palette (Strict) ---
PALETTE_BACKGROUND = "#222831"  # Deep Grey
PALETTE_CONTAINER = "#393E46"  # Lighter Grey
PALETTE_ACCENT = "#948979"  # Muted Earth/Bronze
PALETTE_TEXT = "#DFD0B8"  # Beige
PALETTE_SUCCESS = "#4E9F3D"  # Green
PALETTE_ERROR = "#D83A56"  # Red

# --- Button Styles ---
# Default button style used in ReaderTab
BUTTON_CSS = f"""
    QPushButton {{
        background-color: {PALETTE_CONTAINER};
        color: {PALETTE_TEXT};
        border: 1px solid {PALETTE_ACCENT};
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 14px;
        font-weight: bold;
    }}
    QPushButton:hover {{
        background-color: {PALETTE_ACCENT};
        color: {QR_COLOR_LIGHT};
    }}
    QPushButton:pressed {{
        background-color: {PALETTE_BACKGROUND};
    }}
    QPushButton:disabled {{
        background-color: {PALETTE_BACKGROUND};
        color: {PALETTE_CONTAINER};
        border: 1px solid {PALETTE_CONTAINER};
    }}
"""

# --- Reporting UI (Design 2: Smart Animated Buttons) ---
REPORT_CSS = f"""
.qr-button {{
    display: inline-flex;
    align-items: center;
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

/* --- State C: Coverage (Neutral) --- */
.cov-btn {{
    background-color: {PALETTE_CONTAINER};
    border-left: 5px solid {PALETTE_ACCENT};
    color: {PALETTE_TEXT};
}}
.cov-btn:hover .icon {{
    animation: bounce 0.6s infinite alternate;
}}
"""

# --- Help Button Style ---
HELP_BUTTON_CSS = """
    QPushButton {
        background-color: #333333; /* Deep Gray */
        color: white;
        border-radius: 12px;
        font-weight: bold;
        border: none;
    }
    QPushButton:hover {
        background-color: #555555;
    }
"""
