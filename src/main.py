# main.py

"""
Main entry point for the QR Studio application.
"""

import sys

from PySide6.QtWidgets import QApplication, QDialog

from src import styles  # Import styles module
from src.dialogs import SetupDialog
from src.settings import SettingsManager
from src.window import QRStudioWindow


def main():  # pragma: no cover
    """
    Application bootstrapping.
    Initializes the QApplication and displays the main window.

    Excluded from coverage because it starts the event loop,
    which would block the test suite.
    """
    app = QApplication(sys.argv)

    # Apply global stylesheet derived from farger.txt (Section 1)
    app.setStyleSheet(styles.MAIN_APP_STYLESHEET)

    # First Run Check
    settings = SettingsManager()
    if settings.is_first_run():
        wizard = SetupDialog()
        if wizard.exec() == QDialog.Accepted:
            data = wizard.get_data()
            settings.set_country_codes(data["country_codes"])
            settings.set_default_country(data["default_country"])
            settings.set_setup_completed()
        else:
            # User cancelled setup, maybe exit?
            # Or just continue with defaults (which are now empty/default list)
            # Let's just continue, assuming defaults are safe.
            pass

    # Optional: Set application metadata here later (icon, org name, etc.)

    window = QRStudioWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
