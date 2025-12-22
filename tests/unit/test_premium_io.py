# tests/unit/test_premium_io.py
"""Unit tests for .premium/premium_io.py
Tests SVG export and format handler functionality.
"""

from unittest.mock import Mock

# Import the module under test
# We need to import it conditionally since it's in .premium
import pytest
import segno

from src import styles

# Import the module under test
# We need to import it conditionally since it's in .premium
try:
    try:
        from .premium import premium_io
    except ImportError:
        import sys
        from pathlib import Path

        premium_path = Path(__file__).parent.parent.parent / ".premium"
        if not premium_path.exists():
            raise ImportError("Premium path not found")
        sys.path.insert(0, str(premium_path))
        import premium_io
except ImportError:
    pytest.skip(
        "Premium package not found (local only), skipping tests.",
        allow_module_level=True,
    )


class TestSaveSvg:
    """Test suite for save_svg function."""

    def test_save_svg_basic(self):
        """Verify SVG file is saved with basic parameters."""
        # Arrange
        mock_qr = Mock(spec=segno.QRCode)
        file_path = "test_output.svg"
        scale = 10
        border = 4

        # Act
        premium_io.save_svg(mock_qr, file_path, scale, border)

        # Assert
        mock_qr.save.assert_called_once_with(
            file_path,
            kind="svg",
            scale=scale,
            border=border,
            dark=styles.QR_COLOR_DARK,
            light=styles.QR_COLOR_LIGHT,
        )

    def test_save_svg_with_custom_scale(self):
        """Verify SVG saves correctly with custom scale parameter."""
        # Arrange
        mock_qr = Mock(spec=segno.QRCode)
        file_path = "custom_scale.svg"
        scale = 20
        border = 2

        # Act
        premium_io.save_svg(mock_qr, file_path, scale, border)

        # Assert
        assert mock_qr.save.call_args[1]["scale"] == 20

    def test_save_svg_with_custom_border(self):
        """Verify SVG saves correctly with custom border parameter."""
        # Arrange
        mock_qr = Mock(spec=segno.QRCode)
        file_path = "custom_border.svg"
        scale = 10
        border = 8

        # Act
        premium_io.save_svg(mock_qr, file_path, scale, border)

        # Assert
        assert mock_qr.save.call_args[1]["border"] == 8

    def test_save_svg_uses_correct_colors(self):
        """Verify SVG uses QR_COLOR_DARK and QR_COLOR_LIGHT from styles."""
        # Arrange
        mock_qr = Mock(spec=segno.QRCode)
        file_path = "colors.svg"
        scale = 10
        border = 4

        # Act
        premium_io.save_svg(mock_qr, file_path, scale, border)

        # Assert
        call_kwargs = mock_qr.save.call_args[1]
        assert call_kwargs["dark"] == styles.QR_COLOR_DARK
        assert call_kwargs["light"] == styles.QR_COLOR_LIGHT

    def test_save_svg_kind_is_svg(self):
        """Verify the 'kind' parameter is always 'svg'."""
        # Arrange
        mock_qr = Mock(spec=segno.QRCode)
        file_path = "kind_test.svg"

        # Act
        premium_io.save_svg(mock_qr, file_path, 10, 4)

        # Assert
        assert mock_qr.save.call_args[1]["kind"] == "svg"

    def test_save_svg_with_zero_border(self):
        """Verify SVG saves correctly with zero border."""
        # Arrange
        mock_qr = Mock(spec=segno.QRCode)
        file_path = "no_border.svg"
        scale = 10
        border = 0

        # Act
        premium_io.save_svg(mock_qr, file_path, scale, border)

        # Assert
        assert mock_qr.save.call_args[1]["border"] == 0


class TestGetFormatHandler:
    """Test suite for get_format_handler function."""

    def test_get_format_handler_svg(self):
        """Verify SVG handler is returned for 'svg' format."""
        # Act
        handler = premium_io.get_format_handler("svg")

        # Assert
        assert handler is premium_io.save_svg

    def test_get_format_handler_svg_uppercase(self):
        """Verify SVG handler is returned for 'SVG' format (case-insensitive)."""
        # Act
        handler = premium_io.get_format_handler("SVG")

        # Assert
        assert handler is premium_io.save_svg

    def test_get_format_handler_svg_mixed_case(self):
        """Verify SVG handler is returned for 'SvG' format (case-insensitive)."""
        # Act
        handler = premium_io.get_format_handler("SvG")

        # Assert
        assert handler is premium_io.save_svg

    def test_get_format_handler_unknown_format(self):
        """Verify None is returned for unsupported formats."""
        # Act
        handler = premium_io.get_format_handler("pdf")

        # Assert
        assert handler is None

    def test_get_format_handler_empty_string(self):
        """Verify None is returned for empty format string."""
        # Act
        handler = premium_io.get_format_handler("")

        # Assert
        assert handler is None

    def test_get_format_handler_png_returns_none(self):
        """Verify PNG format returns None (not a premium format)."""
        # Act
        handler = premium_io.get_format_handler("png")

        # Assert
        assert handler is None

    def test_get_format_handler_jpg_returns_none(self):
        """Verify JPG format returns None (not a premium format)."""
        # Act
        handler = premium_io.get_format_handler("jpg")

        # Assert
        assert handler is None
