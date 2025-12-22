# src/styles.py

"""Centralized style definitions for the QR Studio application.
Contains CSS strings, color palettes, and other visual constants.
Updated to use semantic theme dictionary.
"""

# --- Vision Settings ---
VISION_BBOX_COLOR = (0, 255, 0)  # Green
VISION_BBOX_THICKNESS = 3
CAMERA_FEED_MIN_SIZE = (400, 300)

# --- Colors ---
QR_COLOR_DARK = "black"
QR_COLOR_LIGHT = "white"

# --- Semantic Theme Dictionary ---
THEME = {
    "bg": "#01000d",  # main background
    "bg_alt": "#0c0332",  # alternate background
    "text": "#dfdce8",  # primary text
    "text_muted": "#b5b1c5",  # secondary text
    "primary": "#294ebb",  # primary accent
    "primary_hover": "#7a70a0",  # hover accent
    "border": "#494364",  # borders/dividers
    "highlight": "#1770c3",  # alerts/highlights
}

# --- Backward Compatibility / Legacy Palette ---
PALETTE_BACKGROUND = THEME["bg"]
PALETTE_BACKGROUND_GRADIENT_START = THEME["bg_alt"]  # Approximation
PALETTE_BACKGROUND_GRADIENT_END = THEME["bg"]

PALETTE_CONTAINER = THEME["bg_alt"]
PALETTE_ACCENT = THEME["primary"]
PALETTE_ACCENT_HOVER = THEME["primary_hover"]

PALETTE_TEXT = THEME["text"]
PALETTE_TEXT_SECONDARY = THEME["text_muted"]

PALETTE_BORDER = THEME["border"]

PALETTE_SUCCESS = "#22c55e"  # Green 500 (Keep as utility)
PALETTE_ERROR = "#ef4444"  # Red 500 (Keep as utility)


# --- Global App Stylesheet (Qt Style Sheet) ---
MAIN_APP_STYLESHEET = f"""
    QMainWindow, QWidget {{
        background-color: {THEME["bg"]};
        color: {THEME["text"]};
        font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
    }}

    /* --- Group Boxes & Panels --- */
    QGroupBox {{
        background-color: {THEME["bg_alt"]};
        border: 1px solid {THEME["border"]};
        border-radius: 16px;
        margin-top: 1.2em;
        padding-top: 15px;
        font-weight: bold;
        color: {THEME["primary"]};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 15px;
        padding: 0 5px;
        background-color: transparent;
        color: {THEME["primary"]};
    }}

    /* --- Inputs --- */
    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QComboBox {{
        background-color: {THEME["bg_alt"]};
        border: 1px solid {THEME["border"]};
        border-radius: 6px;
        padding: 8px;
        color: {THEME["text"]};
        selection-background-color: {THEME["primary"]};
        selection-color: {THEME["bg"]};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
        border: 1px solid {THEME["primary"]};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 20px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {THEME["bg_alt"]};
        color: {THEME["text"]};
        selection-background-color: {THEME["primary"]};
        selection-color: {THEME["text"]};
    }}

    /* --- Buttons --- */
    QPushButton {{
        background-color: {THEME["primary"]};
        border: 1px solid {THEME["primary"]};
        border-radius: 8px;
        padding: 10px 20px;
        color: {THEME["bg"]};
        font-weight: 600;
        font-size: 14px;
    }}
    QPushButton:hover {{
        background-color: {THEME["primary_hover"]};
        color: {THEME["bg"]};
        border-color: {THEME["primary_hover"]};
    }}
    QPushButton:pressed {{
        background-color: {THEME["bg"]};
        color: {THEME["primary"]};
        border-color: {THEME["primary"]};
    }}
    QPushButton:disabled {{
        border-color: {THEME["border"]};
        color: {THEME["text_muted"]};
        background-color: transparent;
    }}

    /* --- Tabs --- */
    QTabWidget::pane {{
        border: 1px solid {THEME["border"]};
        background-color: {THEME["bg"]};
        border-radius: 8px;
    }}
    QTabBar::tab {{
        background: {THEME["bg"]};
        border: 1px solid {THEME["border"]};
        padding: 10px 24px;
        color: {THEME["text_muted"]};
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        margin-right: 4px;
    }}
    QTabBar::tab:selected {{
        background: {THEME["bg_alt"]};
        color: {THEME["primary"]};
        border-bottom: 2px solid {THEME["primary"]};
        font-weight: bold;
    }}
    QTabBar::tab:hover {{
        color: {THEME["text"]};
        background: {THEME["bg_alt"]};
    }}

    /* --- Scrollbars --- */
    QScrollBar:vertical {{
        background: {THEME["bg"]};
        width: 10px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background: {THEME["border"]};
        min-height: 20px;
        border-radius: 5px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
"""

# --- Button Styles (Legacy/Specific overrides) ---
BUTTON_CSS = f"""
    QPushButton {{
        background-color: {THEME["primary"]};
        color: {THEME["bg"]};
        border: 1px solid {THEME["primary"]};
        border-radius: 8px;
        padding: 8px 16px;
        font-size: 14px;
        font-weight: bold;
    }}
    QPushButton:hover {{
        background-color: {THEME["primary_hover"]};
        color: {THEME["bg"]};
    }}
    QPushButton:pressed {{
        background-color: {THEME["bg"]};
        color: {THEME["primary"]};
    }}
    QPushButton:disabled {{
        background-color: {THEME["bg"]};
        color: {THEME["border"]};
        border: 1px solid {THEME["border"]};
    }}
"""

# --- Reporting UI (Design 2: Smart Animated Buttons) ---
REPORT_CSS = f"""
/* --- Global Report Overrides (pytest-html / coverage) --- */
body {{
    background-color: {THEME["bg"]} !important;
    color: {THEME["text"]} !important;
    font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important;
}}

h1, h2, h3, h4, h5, h6 {{
    color: {THEME["primary"]} !important;
}}

a {{
    color: {THEME["highlight"]} !important;
}}

table {{
    border-collapse: collapse !important;
    width: 100%;
}}

th {{
    background-color: {THEME["bg_alt"]} !important;
    color: {THEME["primary"]} !important;
    border: 1px solid {THEME["border"]} !important;
    padding: 8px !important;
}}

td {{
    border: 1px solid {THEME["border"]} !important;
    padding: 8px !important;
    color: {THEME["text_muted"]} !important;
}}

tr:nth-child(even) {{
    background-color: {THEME["bg_alt"]} !important;
}}

/* --- Smart Buttons --- */
.qr-button {{
    display: inline-flex;
    align-items: center;
    padding: 10px 20px;
    margin: 15px 10px 15px 0;
    font-size: 1rem;
    font-weight: 600;
    color: {THEME["bg"]};
    background-color: {THEME["primary"]};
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
    background-color: {THEME["primary_hover"]};
    color: {THEME["bg"]};
}}

/* --- State A: Clean (Thumbs Up) --- */
.log-btn-clean {{
    background-color: {THEME["bg_alt"]};
    border-left: 5px solid {PALETTE_SUCCESS};
    color: {PALETTE_SUCCESS};
}}
.log-btn-clean:hover .icon {{
    animation: bounce 0.6s infinite alternate;
}}

/* --- State B: Error (Warning Triangle) --- */
.log-btn-error {{
    background-color: {THEME["bg_alt"]};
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
    background-color: {THEME["bg_alt"]};
    border-left: 5px solid {THEME["primary"]};
    color: {THEME["primary"]};
}}
.cov-btn:hover .icon {{
    animation: bounce 0.6s infinite alternate;
}}
"""

# --- Help Button Style ---
HELP_BUTTON_CSS = f"""
    QPushButton {{
        background-color: {THEME["bg_alt"]};
        color: {THEME["text"]};
        border-radius: 12px;
        font-weight: bold;
        border: 1px solid {THEME["border"]};
    }}
    QPushButton:hover {{
        background-color: {THEME["primary"]};
        color: {THEME["bg"]};
        border-color: {THEME["primary"]};
    }}
"""
