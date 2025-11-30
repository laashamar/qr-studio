# tests/unit/test_styles.py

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
