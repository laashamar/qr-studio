# tests/unit/test_styles.py

import re

from src import styles


def test_styles_exports():
    """Verify that styles module exports expected constants."""
    # Colors
    assert hasattr(styles, "QR_COLOR_DARK")
    assert hasattr(styles, "QR_COLOR_LIGHT")

    # Palette
    assert hasattr(styles, "PALETTE_BACKGROUND")
    assert hasattr(styles, "PALETTE_CONTAINER")
    assert hasattr(styles, "PALETTE_ACCENT")
    assert hasattr(styles, "PALETTE_TEXT")
    assert hasattr(styles, "PALETTE_SUCCESS")
    assert hasattr(styles, "PALETTE_ERROR")

    # Vision
    assert hasattr(styles, "VISION_BBOX_COLOR")
    assert hasattr(styles, "VISION_BBOX_THICKNESS")

    # CSS
    assert hasattr(styles, "BUTTON_CSS")
    assert hasattr(styles, "REPORT_CSS")

    # Verify content types
    assert isinstance(styles.VISION_BBOX_COLOR, tuple)
    assert isinstance(styles.BUTTON_CSS, str)
    assert isinstance(styles.REPORT_CSS, str)
    assert "QPushButton" in styles.BUTTON_CSS


def test_report_css_valid_syntax():
    """Verify REPORT_CSS has valid CSS syntax (basic checks)."""
    css = styles.REPORT_CSS

    # Check for balanced braces
    open_braces = css.count("{")
    close_braces = css.count("}")
    assert open_braces == close_braces, (
        f"Unbalanced braces: {open_braces} opening vs {close_braces} closing"
    )

    # Check for common CSS property typos (underscore instead of hyphen)
    invalid_props = re.findall(r"^\s*[a-z]+_[a-z]+\s*:", css, re.MULTILINE)
    assert not invalid_props, (
        f"Invalid CSS property names with underscores: {invalid_props}"
    )
