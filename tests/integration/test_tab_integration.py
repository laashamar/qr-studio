# tests/integration/test_tab_integration.py

import pytest
from PySide6.QtWidgets import QTabWidget

from src.generator import GeneratorTab
from src.image_reader import ImageReaderTab
from src.reader_tab import ReaderTab
from src.window import QRStudioWindow


@pytest.fixture
def main_window(qtbot):
    window = QRStudioWindow()
    qtbot.addWidget(window)
    return window


def test_tabs_initialization(main_window):
    """Test that all tabs are initialized and added to the window."""
    assert isinstance(main_window.tabs, QTabWidget)
    assert main_window.tabs.count() == 3

    # Check Tab 0: Generator
    assert isinstance(main_window.tabs.widget(0), GeneratorTab)
    assert main_window.tabs.tabText(0) == "Generate QR"

    # Check Tab 1: Reader (Camera)
    assert isinstance(main_window.tabs.widget(1), ReaderTab)
    assert main_window.tabs.tabText(1) == "Read QR (Camera)"

    # Check Tab 2: Image Reader
    assert isinstance(main_window.tabs.widget(2), ImageReaderTab)
    assert main_window.tabs.tabText(2) == "Open Image File"


def test_tab_switching(main_window, qtbot):
    """Test switching between tabs."""
    # Start at Tab 0
    main_window.tabs.setCurrentIndex(0)
    assert main_window.tabs.currentIndex() == 0
    assert main_window.tabs.currentWidget() == main_window.generator_tab

    # Switch to Tab 2 (Image Reader)
    main_window.tabs.setCurrentIndex(2)
    assert main_window.tabs.currentIndex() == 2
    assert main_window.tabs.currentWidget() == main_window.image_reader_tab

    # Verify Image Reader UI is accessible
    assert main_window.image_reader_tab.btn_open.isEnabled()

    # Switch back to Tab 1 (Camera Reader)
    main_window.tabs.setCurrentIndex(1)
    assert main_window.tabs.currentIndex() == 1
    assert main_window.tabs.currentWidget() == main_window.reader_tab
