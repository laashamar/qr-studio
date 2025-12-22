# tests/unit/test_premium_builders.py
"""Unit tests for .premium/premium_builders.py
Tests WiFi and vCard content builders.
"""

from unittest.mock import patch

# Import the module under test
import pytest

# Import the module under test
# We need to import it conditionally since it's in .premium
try:
    try:
        from .premium import premium_builders
    except ImportError:
        import sys
        from pathlib import Path

        premium_path = Path(__file__).parent.parent.parent / ".premium"
        if not premium_path.exists():
            raise ImportError("Premium path not found")
        sys.path.insert(0, str(premium_path))
        import premium_builders
except ImportError:
    pytest.skip(
        "Premium package not found (local only), skipping tests.",
        allow_module_level=True,
    )


class TestWiFiContentBuilder:
    """Test suite for WiFiContentBuilder class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.builder = premium_builders.WiFiContentBuilder()

    @patch("premium_builders.helpers.make_wifi_data")
    def test_wifi_builder_with_wpa(self, mock_make_wifi):
        """Verify WPA network configuration is built correctly."""
        # Arrange
        mock_make_wifi.return_value = "WIFI:S:MyNetwork;T:WPA;P:password123;;"
        data = {
            "ssid": "MyNetwork",
            "password": "password123",
            "security": "WPA",
            "hidden": False,
        }

        # Act
        result = self.builder.build(data)

        # Assert
        assert result == "WIFI:S:MyNetwork;T:WPA;P:password123;;"
        mock_make_wifi.assert_called_once_with(
            ssid="MyNetwork",
            password="password123",
            security="WPA",
            hidden=False,
        )
        assert result == "WIFI:S:MyNetwork;T:WPA;P:password123;;"

    @patch("premium_builders.helpers.make_wifi_data")
    def test_wifi_builder_with_wpa3(self, mock_make_wifi):
        """Verify WPA3 network configuration is built correctly."""
        # Arrange
        mock_make_wifi.return_value = "WIFI:S:SecureNet;T:WPA3;P:superSecret;;"
        data = {
            "ssid": "SecureNet",
            "password": "superSecret",
            "security": "WPA3",
            "hidden": False,
        }

        # Act
        self.builder.build(data)

        # Assert
        mock_make_wifi.assert_called_once_with(
            ssid="SecureNet",
            password="superSecret",
            security="WPA3",
            hidden=False,
        )

    @patch("premium_builders.helpers.make_wifi_data")
    def test_wifi_builder_with_no_password(self, mock_make_wifi):
        """Verify open network (nopass) is handled correctly."""
        # Arrange
        mock_make_wifi.return_value = "WIFI:S:OpenNetwork;T:;P:;;"
        data = {
            "ssid": "OpenNetwork",
            "password": None,
            "security": "nopass",
            "hidden": False,
        }

        # Act
        self.builder.build(data)

        # Assert
        # 'nopass' should be converted to None for Segno
        mock_make_wifi.assert_called_once_with(
            ssid="OpenNetwork",
            password=None,
            security=None,
            hidden=False,
        )

    @patch("premium_builders.helpers.make_wifi_data")
    def test_wifi_builder_with_hidden_network(self, mock_make_wifi):
        """Verify hidden SSID is handled correctly."""
        # Arrange
        mock_make_wifi.return_value = "WIFI:S:HiddenNet;T:WPA;P:secret;H:true;;"
        data = {
            "ssid": "HiddenNet",
            "password": "secret",
            "security": "WPA",
            "hidden": True,
        }

        # Act
        self.builder.build(data)

        # Assert
        mock_make_wifi.assert_called_once_with(
            ssid="HiddenNet",
            password="secret",
            security="WPA",
            hidden=True,
        )

    @patch("premium_builders.helpers.make_wifi_data")
    def test_wifi_builder_empty_ssid(self, mock_make_wifi):
        """Verify empty SSID is passed through correctly."""
        # Arrange
        mock_make_wifi.return_value = "WIFI:S:;T:;P:;;"
        data = {
            "ssid": "",
            "password": "",
            "security": "nopass",
            "hidden": False,
        }

        # Act
        self.builder.build(data)

        # Assert
        mock_make_wifi.assert_called_once_with(
            ssid="",
            password="",
            security=None,
            hidden=False,
        )

    @patch("premium_builders.helpers.make_wifi_data")
    def test_wifi_builder_missing_keys(self, mock_make_wifi):
        """Verify missing dictionary keys are handled gracefully."""
        # Arrange
        mock_make_wifi.return_value = "WIFI:S:;T:;P:;;"
        data = {}  # Empty data dict

        # Act
        self.builder.build(data)

        # Assert
        # Should use .get() with defaults
        mock_make_wifi.assert_called_once_with(
            ssid="",
            password=None,
            security=None,
            hidden=False,
        )


class TestVCardContentBuilder:
    """Test suite for VCardContentBuilder class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.builder = premium_builders.VCardContentBuilder()

    @patch("premium_builders.helpers.make_vcard_data")
    def test_vcard_builder_minimal(self, mock_make_vcard):
        """Verify vCard with name only is built correctly."""
        # Arrange
        mock_make_vcard.return_value = "BEGIN:VCARD\nN:Doe;John;;;\nEND:VCARD"
        data = {"name": "John Doe"}

        # Act
        self.builder.build(data)

        # Assert
        mock_make_vcard.assert_called_once()
        call_kwargs = mock_make_vcard.call_args[1]
        assert call_kwargs["name"] == "John Doe"
        assert call_kwargs["displayname"] == "John Doe"

    @patch("premium_builders.helpers.make_vcard_data")
    def test_vcard_builder_full_contact(self, mock_make_vcard):
        """Verify vCard with all fields is built correctly."""
        # Arrange
        mock_make_vcard.return_value = "BEGIN:VCARD\n...\nEND:VCARD"
        data = {
            "name": "Jane Smith",
            "displayname": "Jane Smith",
            "email": "jane@example.com",
            "phone": "+1234567890",
            "org": "Acme Corp",
            "title": "CEO",
            "url": "https://example.com",
            "street": "123 Main St",
            "city": "Metropolis",
            "region": "State",
            "zipcode": "12345",
            "country": "USA",
        }

        # Act
        self.builder.build(data)

        # Assert
        mock_make_vcard.assert_called_once_with(
            name="Jane Smith",
            displayname="Jane Smith",
            email="jane@example.com",
            phone="+1234567890",
            org="Acme Corp",
            title="CEO",
            url="https://example.com",
            street="123 Main St",
            city="Metropolis",
            region="State",
            zipcode="12345",
            country="USA",
        )

    @patch("premium_builders.helpers.make_vcard_data")
    def test_vcard_builder_partial_contact(self, mock_make_vcard):
        """Verify vCard with partial fields is built correctly."""
        # Arrange
        mock_make_vcard.return_value = "BEGIN:VCARD\n...\nEND:VCARD"
        data = {
            "name": "Bob Johnson",
            "email": "bob@example.com",
            "phone": "+9876543210",
        }

        # Act
        self.builder.build(data)

        # Assert
        call_kwargs = mock_make_vcard.call_args[1]
        assert call_kwargs["name"] == "Bob Johnson"
        assert call_kwargs["email"] == "bob@example.com"
        assert call_kwargs["phone"] == "+9876543210"
        assert call_kwargs["org"] is None
        assert call_kwargs["title"] is None

    @patch("premium_builders.helpers.make_vcard_data")
    def test_vcard_builder_empty_name(self, mock_make_vcard):
        """Verify vCard with empty name is handled."""
        # Arrange
        mock_make_vcard.return_value = "BEGIN:VCARD\nN:;;;\nEND:VCARD"
        data = {"name": ""}

        # Act
        self.builder.build(data)

        # Assert
        call_kwargs = mock_make_vcard.call_args[1]
        assert call_kwargs["name"] == ""
        assert call_kwargs["displayname"] == ""

    @patch("premium_builders.helpers.make_vcard_data")
    def test_vcard_builder_displayname_fallback(self, mock_make_vcard):
        """Verify displayname falls back to name if not provided."""
        # Arrange
        mock_make_vcard.return_value = "BEGIN:VCARD\n...\nEND:VCARD"
        data = {"name": "Alice Wonder"}
        # displayname is not in data

        # Act
        self.builder.build(data)

        # Assert
        call_kwargs = mock_make_vcard.call_args[1]
        assert call_kwargs["displayname"] == "Alice Wonder"

    @patch("premium_builders.helpers.make_vcard_data")
    def test_vcard_builder_custom_displayname(self, mock_make_vcard):
        """Verify custom displayname overrides name."""
        # Arrange
        mock_make_vcard.return_value = "BEGIN:VCARD\n...\nEND:VCARD"
        data = {
            "name": "Robert Smith",
            "displayname": "Bob Smith",
        }

        # Act
        self.builder.build(data)

        # Assert
        call_kwargs = mock_make_vcard.call_args[1]
        assert call_kwargs["name"] == "Robert Smith"
        assert call_kwargs["displayname"] == "Bob Smith"

    @patch("premium_builders.helpers.make_vcard_data")
    def test_vcard_builder_missing_keys(self, mock_make_vcard):
        """Verify missing dictionary keys return None for optional fields."""
        # Arrange
        mock_make_vcard.return_value = "BEGIN:VCARD\n...\nEND:VCARD"
        data = {}  # Empty data dict

        # Act
        self.builder.build(data)

        # Assert
        call_kwargs = mock_make_vcard.call_args[1]
        assert call_kwargs["name"] == ""
        assert call_kwargs["email"] is None
        assert call_kwargs["phone"] is None
        assert call_kwargs["org"] is None
