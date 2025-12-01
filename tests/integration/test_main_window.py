# tests/integration/test_main_window.py

"""
Integration tests for the Main Window.
Verifies structure, instantiation, and tab loading.
"""

from PySide6.QtWidgets import QTabWidget

from src import config
from src.window import QRStudioWindow


def test_main_window_structure(qtbot):
    """
    Verify the main window instantiates with the correct title and tabs.
    """
    window = QRStudioWindow()
    qtbot.addWidget(window)

    # Check Window Properties
    assert window.windowTitle() == config.WINDOW_TITLE

    # Check Central Widget Structure
    tabs = window.findChild(QTabWidget)
    assert tabs is not None
    assert tabs.count() == 3

    # Verify Tab Titles
    assert tabs.tabText(0) == "Generate QR"
    assert tabs.tabText(1) == "Read QR (Camera)"


def test_main_window_resize(qtbot):
    """
    Verify window resizing logic (basic crash test for layout constraints).
    """
    window = QRStudioWindow()
    qtbot.addWidget(window)
    window.show()

    window.resize(1200, 768)

    assert window.width() == 1200
    assert window.height() == 768
