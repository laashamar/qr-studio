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


def test_wifi_dialog_security_warning(qtbot):
    dialog = WifiDialog()
    qtbot.addWidget(dialog)

    # Mock QMessageBox to prevent blocking and verify interaction
    with (
        patch("PySide6.QtWidgets.QMessageBox.exec") as mock_exec,
        patch("PySide6.QtWidgets.QMessageBox.clickedButton") as _,
    ):
        # Simulate selecting "Not Encrypted"
        # We need to mock the return of the message box to be the "Protect" button
        # But we can't easily access the button instance created inside the method.
        # Instead, we can verify that exec was called.

        # To properly test the button logic, we might need to mock addButton too
        # or rely on the fact that we can't easily click it in a unit test without
        # more complex mocking.
        # Let's just verify the warning triggers.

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


def test_phone_dialog(qtbot):
    dialog = PhoneDialog()
    qtbot.addWidget(dialog)

    # Test that items are populated from config
    assert dialog.region_combo.count() == len(config.COUNTRY_CODES)
    assert dialog.region_combo.itemText(0) == config.COUNTRY_CODES[0]

    # Test with default region (first item) or set one
    dialog.region_combo.setCurrentText("US (+1)")
    dialog.number_input.setText("2025550123")

    data = dialog.get_data()
    # Validator should format it
    assert data["phone"] == "+12025550123"


def test_sms_dialog(qtbot):
    dialog = SMSDialog()
    qtbot.addWidget(dialog)

    dialog.region_combo.setCurrentText("US (+1)")
    dialog.phone_input.setText("2025550123")
    dialog.message_input.setPlainText("Hello SMS")

    data = dialog.get_data()
    assert data["phone"] == "+12025550123"
    assert data["message"] == "Hello SMS"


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
        # Dialog should not be accepted (result is not set to Accepted yet
        # if we didn't call super().accept())
        # But QDialog.accept() closes the window.
        # Since we mocked the exception handler, super().accept() is NOT called.
        assert dialog.result() != QDialog.Accepted

    # Valid data
    dialog.ssid_input.setText("ValidSSID")
    dialog.password_input.setText("password123")  # WPA requires password

    with patch("PySide6.QtWidgets.QDialog.accept") as mock_super_accept:
        dialog.accept()
        mock_super_accept.assert_called_once()
