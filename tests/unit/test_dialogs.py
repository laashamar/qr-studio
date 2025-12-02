# tests/unit/test_dialogs.py
from unittest.mock import patch

from PySide6.QtWidgets import QDialog

from src import config
from src.dialogs import (
    EmailDialog,
    PhoneDialog,
    SMSDialog,
    VCardDialog,
    WifiDialog,
    get_dialog_class,
)


def test_get_dialog_class():
    assert get_dialog_class(config.QR_TYPE_WIFI) == WifiDialog
    assert get_dialog_class(config.QR_TYPE_VCARD) == VCardDialog
    assert get_dialog_class(config.QR_TYPE_EMAIL) == EmailDialog
    assert get_dialog_class(config.QR_TYPE_PHONE) == PhoneDialog
    assert get_dialog_class(config.QR_TYPE_SMS) == SMSDialog
    assert get_dialog_class("unknown") is None


def test_wifi_dialog(qtbot):
    dialog = WifiDialog()
    qtbot.addWidget(dialog)

    # Test default state
    assert dialog.encryption_combo.currentText() == "WPA/WPA2"

    # Set values
    dialog.ssid_input.setText("MyWifi")
    dialog.password_input.setText("secret123")

    # Test get_data
    data = dialog.get_data()
    assert data["ssid"] == "MyWifi"
    assert data["password"] == "secret123"
    assert data["encryption"] == "WPA"


def test_wifi_dialog_initial_data(qtbot):
    initial = {"ssid": "Home", "password": "pass", "encryption": "WPA"}
    dialog = WifiDialog(initial_data=initial)
    qtbot.addWidget(dialog)

    assert dialog.ssid_input.text() == "Home"
    assert dialog.password_input.text() == "pass"
    assert dialog.encryption_combo.currentText() == "WPA/WPA2"


def test_wifi_dialog_security_warning(qtbot):
    dialog = WifiDialog()
    qtbot.addWidget(dialog)

    # Mock QMessageBox to prevent blocking and verify interaction
    with (
        patch("PySide6.QtWidgets.QMessageBox.exec") as mock_exec,
        patch("PySide6.QtWidgets.QMessageBox.clickedButton") as _,
    ):
        dialog.encryption_combo.setCurrentText("Not Encrypted")
        mock_exec.assert_called_once()


def test_vcard_dialog(qtbot):
    dialog = VCardDialog()
    qtbot.addWidget(dialog)

    dialog.name_input.setText("John Doe")
    dialog.email_input.setText("john@example.com")
    # Use a valid US number
    dialog.phone_input.setText("+1 202-555-0123")

    data = dialog.get_data()
    assert data["name"] == "John Doe"
    assert data["email"] == "john@example.com"
    assert data["phone"] == "+12025550123"


def test_vcard_dialog_initial_data(qtbot):
    initial = {
        "name": "Jane Doe",
        "email": "jane@example.com",
        "phone": "+12025550123",
    }
    dialog = VCardDialog(initial_data=initial)
    qtbot.addWidget(dialog)

    assert dialog.name_input.text() == "Jane Doe"
    assert dialog.email_input.text() == "jane@example.com"
    assert dialog.phone_input.text() == "+12025550123"


def test_email_dialog(qtbot):
    dialog = EmailDialog()
    qtbot.addWidget(dialog)

    dialog.email_input.setText("test@example.com")
    dialog.subject_input.setText("Hello")
    dialog.body_input.setPlainText("World")

    data = dialog.get_data()
    assert data["email"] == "test@example.com"
    assert data["subject"] == "Hello"
    assert data["body"] == "World"


def test_email_dialog_initial_data(qtbot):
    initial = {"email": "foo@bar.com", "subject": "Hi", "body": "There"}
    dialog = EmailDialog(initial_data=initial)
    qtbot.addWidget(dialog)

    assert dialog.email_input.text() == "foo@bar.com"
    assert dialog.subject_input.text() == "Hi"
    assert dialog.body_input.toPlainText() == "There"


def test_phone_dialog(qtbot):
    """
    Test PhoneDialog initialization and data retrieval.
    Mocks SettingsManager to ensure deterministic default values.
    """
    # Mock SettingsManager to return standard config values regardless of
    # local user settings
    with patch("src.dialogs.SettingsManager") as MockSettings:
        mock_instance = MockSettings.return_value
        mock_instance.get_country_codes.return_value = config.COUNTRY_CODES
        mock_instance.get_default_country.return_value = config.COUNTRY_CODES[0]

        dialog = PhoneDialog()
        qtbot.addWidget(dialog)

        # Test that items are populated from config (via mock)
        assert dialog.region_combo.count() == len(config.COUNTRY_CODES)
        assert dialog.region_combo.itemText(0) == config.COUNTRY_CODES[0]

        # Test with default region (first item) or set one
        # Ensure we pick a value we know exists in our mocked list
        target_region = "US (+1)"
        if target_region in config.COUNTRY_CODES:
            dialog.region_combo.setCurrentText(target_region)

        dialog.number_input.setText("2025550123")

        data = dialog.get_data()
        # Validator should format it
        assert data["phone"] == "+12025550123"


def test_phone_dialog_initial_data(qtbot):
    with patch("src.dialogs.SettingsManager") as MockSettings:
        mock_instance = MockSettings.return_value
        mock_instance.get_country_codes.return_value = config.COUNTRY_CODES
        mock_instance.get_default_country.return_value = config.COUNTRY_CODES[0]

        initial = {"phone": "+12025550123"}
        dialog = PhoneDialog(initial_data=initial)
        qtbot.addWidget(dialog)

        assert dialog.number_input.text() == "+12025550123"


def test_sms_dialog(qtbot):
    # SMSDialog also uses SettingsManager, so we should ideally mock it here too
    # for safety,
    # though the test only checks functionality, not specific defaults.
    with patch("src.dialogs.SettingsManager") as MockSettings:
        mock_instance = MockSettings.return_value
        mock_instance.get_country_codes.return_value = config.COUNTRY_CODES

        dialog = SMSDialog()
        qtbot.addWidget(dialog)

        dialog.region_combo.setCurrentText("US (+1)")
        dialog.phone_input.setText("2025550123")
        dialog.message_input.setPlainText("Hello SMS")

        data = dialog.get_data()
        assert data["phone"] == "+12025550123"
        assert data["message"] == "Hello SMS"


def test_sms_dialog_initial_data(qtbot):
    with patch("src.dialogs.SettingsManager") as MockSettings:
        mock_instance = MockSettings.return_value
        mock_instance.get_country_codes.return_value = config.COUNTRY_CODES

        initial = {"phone": "+12025550123", "message": "Hey"}
        dialog = SMSDialog(initial_data=initial)
        qtbot.addWidget(dialog)

        assert dialog.phone_input.text() == "+12025550123"
        assert dialog.message_input.toPlainText() == "Hey"


def test_base_dialog_accept(qtbot):
    """Test the accept method logic in BaseQRDialog."""
    # We use WifiDialog as a concrete implementation
    dialog = WifiDialog()
    qtbot.addWidget(dialog)

    # Invalid data (empty SSID)
    dialog.ssid_input.setText("")

    # Mock QMessageBox to catch the error warning
    with patch("PySide6.QtWidgets.QMessageBox.warning") as mock_warning:
        dialog.accept()
        mock_warning.assert_called_once()
        # Dialog should not be accepted
        assert dialog.result() != QDialog.Accepted

    # Valid data
    dialog.ssid_input.setText("ValidSSID")
    dialog.password_input.setText("password123")  # WPA requires password

    with patch("PySide6.QtWidgets.QDialog.accept") as mock_super_accept:
        dialog.accept()
        mock_super_accept.assert_called_once()
