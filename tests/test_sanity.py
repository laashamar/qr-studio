#test_sanity.py

"""
Sanity tests to verify project structure and dependencies.
"""
import pytest
import cv2
import segno
from PySide6.QtWidgets import QMainWindow
# Updated import path: Directly from window.py
from src.window import QRStudioWindow

def test_dependencies_importable():
    """
    Verify that critical libraries are installed and importable.
    """
    assert cv2.__version__ is not None
    assert segno.__version__ is not None

def test_window_creation(qtbot):
    """
    Test that the main window can be instantiated.
    """
    window = QRStudioWindow()
    qtbot.addWidget(window)

    assert window.windowTitle() == "QR Studio"
    assert isinstance(window, QMainWindow)
    
    # Verify that we actually have 2 tabs created
    assert window.tabs.count() == 2
    assert window.tabs.tabText(0) == "Generate QR"
    assert window.tabs.tabText(1) == "Read QR"