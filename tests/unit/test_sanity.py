# test_sanity.py

"""
Sanity tests to verify project structure, dependencies, and configuration.
"""

import cv2
import segno
from PySide6.QtWidgets import QMainWindow

from src import config

# Updated import path: Directly from window.py
from src.window import QRStudioWindow


def test_dependencies_importable():
    """
    Verify that critical libraries are installed and importable.
    """
    assert cv2.__version__ is not None
    assert segno.__version__ is not None


def test_configuration_constants():
    """
    Verify that critical configuration constants are accessible and valid.
    """
    assert config.WINDOW_TITLE == "QR Studio"
    assert config.QR_SCALE_DEFAULT > 0
    assert config.QR_BORDER_DEFAULT >= 0
    assert "M (Medium)" in config.QR_ERROR_LEVELS
    assert config.QR_COLOR_DARK == "black"


def test_window_creation(qtbot):
    """
    Test that the main window can be instantiated.
    """
    window = QRStudioWindow()
    qtbot.addWidget(window)

    assert window.windowTitle() == config.WINDOW_TITLE
    assert isinstance(window, QMainWindow)

    # Verify that we actually have 2 tabs created
    assert window.tabs.count() == 2
    assert window.tabs.tabText(0) == "Generate QR"
    assert window.tabs.tabText(1) == "Read QR"
