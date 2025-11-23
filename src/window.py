# window.py

"""
Defines the main application window and high-level UI structure.
"""
from PySide6.QtWidgets import (
    QMainWindow, 
    QWidget, 
    QVBoxLayout, 
    QTabWidget, 
    QLabel
)
from PySide6.QtCore import Qt

class QRStudioWindow(QMainWindow):
    """
    The main window for QR Studio. 
    Orchestrates the primary tabs: Generator and Reader.
    """
    def __init__(self):
        super().__init__()
        
        # Window Setup
        self.setWindowTitle("QR Studio")
        self.resize(800, 600) # Slightly larger default size

        # Main Layout Container
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Initialize the Tab Widget
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # Add the specific tabs (Placeholders for now)
        self.init_generator_tab()
        self.init_reader_tab()

        # Basic styling to ensure it doesn't look cramped
        main_layout.setContentsMargins(10, 10, 10, 10)

    def init_generator_tab(self):
        """
        Initializes the QR Generator tab.
        Currently a placeholder.
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Placeholder content
        label = QLabel("QR Generator Module (Coming Soon)")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        
        self.tabs.addTab(tab, "Generate QR")

    def init_reader_tab(self):
        """
        Initializes the QR Reader/Camera tab.
        Currently a placeholder.
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Placeholder content
        label = QLabel("QR Reader/Camera Module (Coming Soon)")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        
        self.tabs.addTab(tab, "Read QR")