# src/dialogs.py
"""
Dialog components for user input validation and configuration.
"""

from typing import Any, Dict, Optional, Type

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
    QWizard,
    QWizardPage,
)

from src import config
from src.settings import SettingsManager
from src.utils import validators


class BaseQRDialog(QDialog):
    """Base dialog for QR input."""

    def __init__(
        self,
        parent=None,
        title="QR Input",
        initial_data: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.initial_data = initial_data or {}
        self.setModal(True)
        self.layout = QVBoxLayout(self)
        self.form_layout = QFormLayout()
        self.layout.addLayout(self.form_layout)

        self.button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)

    def get_data(self) -> Dict[str, Any]:
        """Return the validated data."""
        raise NotImplementedError

    def accept(self):
        """Validate before accepting."""
        try:
            self.get_data()  # This should raise ValueError if invalid
            super().accept()
        except ValueError as e:
            QMessageBox.warning(self, "Validation Error", str(e))


class WifiDialog(BaseQRDialog):
    """Dialog for configuring Wi-Fi QR code parameters."""

    def __init__(self, parent=None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent, "Wi-Fi Network", initial_data)
        self.ssid_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.encryption_combo = QComboBox()
        self.encryption_combo.addItems(list(config.WIFI_ENCRYPTION_OPTS.keys()))
        self.encryption_combo.currentTextChanged.connect(self.check_security_risk)

        self.form_layout.addRow("SSID:", self.ssid_input)
        self.form_layout.addRow("Encryption:", self.encryption_combo)
        self.form_layout.addRow("Password:", self.password_input)

        if self.initial_data:
            self.ssid_input.setText(self.initial_data.get("ssid", ""))
            self.password_input.setText(self.initial_data.get("password", ""))
            # Reverse lookup for encryption combo
            enc_val = self.initial_data.get("encryption", config.WIFI_ENC_WPA)
            for label, val in config.WIFI_ENCRYPTION_OPTS.items():
                if val == enc_val:
                    self.encryption_combo.setCurrentText(label)
                    break

    def check_security_risk(self, text):
        """Warn user if 'Not Encrypted' is selected."""
        if text == "Not Encrypted":
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("Security Risk")
            msg.setText("Do you really want to expose your guests to danger?")

            # Custom Buttons
            btn_protect = msg.addButton("I' Protect", QMessageBox.ButtonRole.RejectRole)
            # We assign the button to a variable to ensure it's added,
            # even if we don't use the variable directly.
            _ = msg.addButton("Hackers Welcome", QMessageBox.ButtonRole.AcceptRole)

            msg.exec()

            if msg.clickedButton() == btn_protect:
                # Revert to WPA/WPA2 (index 0 usually)
                self.encryption_combo.setCurrentIndex(0)

    def get_data(self) -> Dict[str, Any]:
        """Return validated Wifi config."""
        enc_label = self.encryption_combo.currentText()
        enc_value = config.WIFI_ENCRYPTION_OPTS.get(enc_label, config.WIFI_ENC_WPA)
        return validators.validate_wifi(
            self.ssid_input.text(),
            self.password_input.text(),
            enc_value,
        )


class VCardDialog(BaseQRDialog):
    """Dialog for configuring vCard (Contact) QR code parameters."""

    def __init__(self, parent=None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent, "vCard Contact", initial_data)
        self.name_input = QLineEdit()
        self.email_input = QLineEdit()
        self.phone_input = QLineEdit()

        self.form_layout.addRow("Name:", self.name_input)
        self.form_layout.addRow("Email:", self.email_input)
        self.form_layout.addRow("Phone:", self.phone_input)

        if self.initial_data:
            self.name_input.setText(self.initial_data.get("name", ""))
            self.email_input.setText(self.initial_data.get("email", ""))
            self.phone_input.setText(self.initial_data.get("phone", ""))

    def get_data(self) -> Dict[str, Any]:
        """Return validated vCard config."""
        return validators.validate_vcard_fields(
            self.name_input.text(), self.email_input.text(), self.phone_input.text()
        )


class EmailDialog(BaseQRDialog):
    """Dialog for configuring Email QR code parameters."""

    def __init__(self, parent=None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent, "Send Email", initial_data)
        self.email_input = QLineEdit()
        self.subject_input = QLineEdit()
        self.body_input = QTextEdit()

        self.form_layout.addRow("To:", self.email_input)
        self.form_layout.addRow("Subject:", self.subject_input)
        self.form_layout.addRow("Body:", self.body_input)

        if self.initial_data:
            self.email_input.setText(self.initial_data.get("email", ""))
            self.subject_input.setText(self.initial_data.get("subject", ""))
            self.body_input.setPlainText(self.initial_data.get("body", ""))

    def get_data(self) -> Dict[str, Any]:
        """Return validated Email config."""
        return validators.validate_email_payload(
            self.email_input.text(),
            self.subject_input.text(),
            self.body_input.toPlainText(),
        )


class PhoneDialog(BaseQRDialog):
    """Dialog for configuring Phone QR code parameters."""

    def __init__(self, parent=None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent, "Phone Number", initial_data)
        self.region_combo = QComboBox()
        # Load from settings
        settings = SettingsManager()
        codes = settings.get_country_codes()
        default = settings.get_default_country()

        self.region_combo.addItems(codes)
        self.region_combo.setCurrentText(default)
        self.region_combo.setEditable(True)  # Allow custom regions
        self.number_input = QLineEdit()

        self.form_layout.addRow("Region:", self.region_combo)
        self.form_layout.addRow("Number:", self.number_input)

        if self.initial_data:
            # We only have the full phone number in initial_data usually.
            # Splitting region/number is hard without phonenumbers lib logic here.
            # For now, just put the whole thing in number input and let user fix it?
            # Or if we saved region separately? We currently don't save region
            # separately in get_data.
            # We'll just put the full number in number_input.
            self.number_input.setText(self.initial_data.get("phone", ""))

    def get_data(self) -> Dict[str, Any]:
        """Return validated Phone config."""
        # Extract region code from combo (e.g. "NO (+47)" -> "NO")
        # Or just pass None and let phonenumbers handle it if full number provided
        region_text = self.region_combo.currentText()
        region = region_text.split(" ")[0] if " " in region_text else region_text

        # If user typed a manual code that doesn't look like a region code,
        # we might want to be careful.
        # But validators.validate_phone handles region=None.

        return {"phone": validators.validate_phone(self.number_input.text(), region)}


class SMSDialog(BaseQRDialog):
    """Dialog for configuring SMS QR code parameters."""

    def __init__(self, parent=None, initial_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent, "Send SMS", initial_data)
        self.region_combo = QComboBox()
        # Load from settings
        settings = SettingsManager()
        codes = settings.get_country_codes()
        self.region_combo.addItems(codes)
        self.region_combo.setEditable(True)
        self.phone_input = QLineEdit()
        self.message_input = QTextEdit()

        self.form_layout.addRow("Region:", self.region_combo)
        self.form_layout.addRow("Phone:", self.phone_input)
        self.form_layout.addRow("Message:", self.message_input)

        if self.initial_data:
            self.phone_input.setText(self.initial_data.get("phone", ""))
            self.message_input.setPlainText(self.initial_data.get("message", ""))

    def get_data(self) -> Dict[str, Any]:
        """Return validated SMS config."""
        region_text = self.region_combo.currentText()
        region = region_text.split(" ")[0] if " " in region_text else region_text

        phone = validators.validate_phone(self.phone_input.text(), region)
        return {"phone": phone, "message": self.message_input.toPlainText()}


def get_dialog_class(qr_type_key: str) -> Optional[Type[QDialog]]:
    """Return the dialog class corresponding to the given QR type key."""
    mapping = {
        config.QR_TYPE_WIFI: WifiDialog,
        config.QR_TYPE_VCARD: VCardDialog,
        config.QR_TYPE_EMAIL: EmailDialog,
        config.QR_TYPE_PHONE: PhoneDialog,
        config.QR_TYPE_SMS: SMSDialog,
    }
    return mapping.get(qr_type_key)


class SetupDialog(QWizard):
    """First-run setup wizard to configure country codes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Welcome to QR Studio")
        self.setWizardStyle(QWizard.WizardStyle.ModernStyle)

        # Pages
        self.page_residence = QWizardPage()
        self.page_residence.setTitle("Country of Residence")
        self.page_residence.setSubTitle("Please select your country of residence.")

        self.page_additional = QWizardPage()
        self.page_additional.setTitle("Additional Countries")
        self.page_additional.setSubTitle(
            "Do you need to generate codes for other countries?"
        )

        # Page 1: Residence
        layout1 = QVBoxLayout()
        self.lbl_residence = QLabel("Select your country:")
        self.combo_residence = QComboBox()
        self.all_codes = validators.get_all_country_codes()
        self.combo_residence.addItems(self.all_codes)

        # Try to set a reasonable default (e.g. US or system locale if possible,
        # but US is safe fallback)
        # Or just leave at first item (AD +376)
        # Let's try to find "US (+1)" or "NO (+47)" as a better default if available
        default_idx = self.combo_residence.findText("US (+1)")
        if default_idx != -1:
            self.combo_residence.setCurrentIndex(default_idx)

        layout1.addWidget(self.lbl_residence)
        layout1.addWidget(self.combo_residence)
        self.page_residence.setLayout(layout1)

        # Page 2: Additional
        layout2 = QVBoxLayout()
        self.chk_need_more = QCheckBox("I need access to other country codes")
        self.list_additional = QListWidget()
        self.list_additional.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.list_additional.addItems(self.all_codes)
        self.list_additional.setEnabled(False)

        self.chk_need_more.toggled.connect(self.list_additional.setEnabled)

        layout2.addWidget(self.chk_need_more)
        layout2.addWidget(self.list_additional)
        self.page_additional.setLayout(layout2)

        self.addPage(self.page_residence)
        self.addPage(self.page_additional)

    def get_data(self) -> Dict[str, Any]:
        """Return the configured settings."""
        residence = self.combo_residence.currentText()
        selected_codes = [residence]

        if self.chk_need_more.isChecked():
            for item in self.list_additional.selectedItems():
                txt = item.text()
                if txt != residence:
                    selected_codes.append(txt)

        # Sort to keep it tidy, but keep residence first?
        # User requested residence as default, so we just need to know which one
        # is default.
        # The list order in combo box usually matters less if we set current index.
        # But let's sort the additional ones.
        selected_codes = sorted(list(set(selected_codes)))  # Remove duplicates and sort

        return {"default_country": residence, "country_codes": selected_codes}


class LicenseActivationDialog(QDialog):
    """Dialog for entering and validating license keys to activate premium features."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Activate Premium Features COMING SOON!")
        self.setModal(True)
        self.setMinimumWidth(400)

        self.layout = QVBoxLayout(self)

        # Instructions
        instructions = QLabel(
            "Enter your license key to unlock premium features:\n"
            "• Wi-Fi QR codes\n"
            "• vCard contact QR codes\n"
            "• High error correction levels (Q, H)\n"
            "• SVG export format"
        )
        instructions.setWordWrap(True)
        self.layout.addWidget(instructions)

        # License key input
        self.form_layout = QFormLayout()
        self.license_input = QLineEdit()
        self.license_input.setPlaceholderText("Coming soon")
        self.license_input.setEnabled(False)  # Disabled for now
        self.form_layout.addRow("License Key:", self.license_input)
        self.layout.addLayout(self.form_layout)

        # Buttons
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.button_box.accepted.connect(self.validate_and_accept)
        self.button_box.rejected.connect(self.reject)

        # Disable OK button since feature is not ready
        self.button_box.button(QDialogButtonBox.Ok).setEnabled(False)

        self.layout.addWidget(self.button_box)

        self._license_key = ""

    def validate_and_accept(self):
        """Validate the license key before accepting."""
        # TODO: Restore logic when Premium is ready
        self.reject()

        # Original logic commented out for future reference:
        """
        from src.services.license_validator import validate_license

        license_key = self.license_input.text().strip()

        if not license_key:
            QMessageBox.warning(self, "Invalid License", "Please enter a license key.")
            return

        if validate_license(license_key):
            self._license_key = license_key
            self.accept()
        else:
            QMessageBox.critical(
                self,
                "Invalid License",
                "The license key you entered is invalid.\\nPlease check and try again.",
            )
        """

    def get_license_key(self) -> str:
        """Get the validated license key."""
        return self._license_key
