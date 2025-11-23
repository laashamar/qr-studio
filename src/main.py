# main.py

"""
Main entry point for the QR Studio application.
"""
import sys
from PySide6.QtWidgets import QApplication
from src.window import QRStudioWindow

def main():  # pragma: no cover
    """
    Application bootstrapping.
    Initializes the QApplication and displays the main window.
    
    Excluded from coverage because it starts the event loop,
    which would block the test suite.
    """
    app = QApplication(sys.argv)
    
    # Optional: Set application metadata here later (icon, org name, etc.)
    
    window = QRStudioWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()