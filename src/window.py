# window.py

"""
Defines the main application window and high-level UI structure.
"""

from PySide6.QtWidgets import QMainWindow, QTabWidget, QVBoxLayout, QWidget

from src import config
from src.generator import GeneratorTab
from src.image_reader import ImageReaderTab
from src.reader_tab import ReaderTab


class QRStudioWindow(QMainWindow):
    """
    The main window for QR Studio.
    Orchestrates the primary tabs: Generator and Reader.
    """

    def __init__(self):
        super().__init__()

        # Window Setup
        # Window Setup
        self.setWindowTitle(config.WINDOW_TITLE)
        self.resize(
            config.WINDOW_DEFAULT_WIDTH, config.WINDOW_DEFAULT_HEIGHT
        )  # Slightly larger default size

        # Main Layout Container
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Initialize the Tab Widget
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # Add the specific tabs
        self.init_generator_tab()
        self.init_reader_tab()
        self.init_image_reader_tab()

        # Basic styling to ensure it doesn't look cramped
        main_layout.setContentsMargins(10, 10, 10, 10)

    def init_generator_tab(self):
        """
        Initializes the QR Generator tab.
        """
        self.generator_tab = GeneratorTab()
        self.tabs.addTab(self.generator_tab, "Generate QR")

    def init_reader_tab(self):
        """
        Initializes the QR Reader/Camera tab.
        """
        self.reader_tab = ReaderTab()
        self.tabs.addTab(self.reader_tab, "Read QR (Camera)")

    def init_image_reader_tab(self):
        """
        Initializes the Image Reader tab.
        """
        self.image_reader_tab = ImageReaderTab()
        self.tabs.addTab(self.image_reader_tab, "Open Image File")
