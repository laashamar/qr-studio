# tests/unit/test_config.py

"""
Unit tests for configuration constants.
Ensures critical settings are present and valid.
"""

from src import config


def test_window_settings():
    """Verify window dimension constants are reasonable integers."""
    assert isinstance(config.WINDOW_DEFAULT_WIDTH, int)
    assert isinstance(config.WINDOW_DEFAULT_HEIGHT, int)
    assert config.WINDOW_DEFAULT_WIDTH > 0
    assert config.WINDOW_DEFAULT_HEIGHT > 0
    assert config.WINDOW_TITLE == "QR Studio"


def test_qr_error_levels():
    """Verify QR error correction levels map to valid Segno keys."""
    valid_keys = ["L", "M", "Q", "H"]
    assert isinstance(config.QR_ERROR_LEVELS, dict)

    for label, key in config.QR_ERROR_LEVELS.items():
        assert isinstance(label, str)
        assert key in valid_keys


def test_qr_parameters():
    """Verify QR generation parameters (scale, border) boundaries."""
    assert config.QR_SCALE_MIN >= 1
    assert config.QR_SCALE_MAX > config.QR_SCALE_MIN
    assert config.QR_BORDER_MIN >= 0

    # Ensure defaults are within valid ranges
    assert config.QR_SCALE_MIN <= config.QR_SCALE_DEFAULT <= config.QR_SCALE_MAX
    assert config.QR_BORDER_MIN <= config.QR_BORDER_DEFAULT <= config.QR_BORDER_MAX


def test_colors():
    """Verify color constants are defined."""
    assert config.QR_COLOR_DARK is not None
    assert config.QR_COLOR_LIGHT is not None
