# src/camera/diagnostics.py
"""
Camera diagnostics widget for error handling and camera testing.

Provides a UI overlay for displaying camera errors and running diagnostic tests
to identify working camera devices.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QProgressBar,
    QPushButton,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from src import styles


class CameraErrorWidget(QWidget):
    """
    Overlay widget to display camera errors and diagnostic controls.

    Displays error messages, provides access to camera diagnostics, and
    allows users to switch to alternative working cameras when available.
    """

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        """
        Initialize the error widget UI layout.

        Creates a centered layout with icon, message label, spinner,
        and action buttons (diagnose and switch camera).
        """
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        # Style the container
        self.setStyleSheet(
            f"background-color: {styles.PALETTE_CONTAINER}; border-radius: 8px;"
        )

        # Icon
        self.icon_label = QLabel()
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxCritical)
        self.icon_label.setPixmap(icon.pixmap(64, 64))
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)

        # Error Message
        self.msg_label = QLabel("Camera Error")
        self.msg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.msg_label.setStyleSheet(
            f"color: {styles.PALETTE_TEXT}; font-size: 16px; "
            f"font-weight: bold; padding: 10px;"
        )
        self.msg_label.setWordWrap(True)
        layout.addWidget(self.msg_label)

        # Spinner (Indeterminate)
        self.spinner = QProgressBar()
        self.spinner.setRange(0, 0)  # Indeterminate
        self.spinner.setTextVisible(False)
        self.spinner.setFixedWidth(200)
        self.spinner.setStyleSheet(
            f"QProgressBar {{ border: 1px solid {styles.PALETTE_ACCENT}; "
            f"border-radius: 4px; background: {styles.PALETTE_BACKGROUND}; }}"
            f"QProgressBar::chunk {{ background-color: {styles.PALETTE_ACCENT}; }}"
        )
        self.spinner.hide()
        layout.addWidget(self.spinner, alignment=Qt.AlignmentFlag.AlignCenter)

        # Buttons Layout
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(10)

        # Diagnose Button
        self.btn_diagnose = QPushButton("Run Diagnostics")
        self.btn_diagnose.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_diagnose.setStyleSheet(styles.BUTTON_CSS)
        btn_layout.addWidget(self.btn_diagnose)

        # Switch Camera Button
        self.btn_switch = QPushButton("Switch Camera")
        self.btn_switch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_switch.setStyleSheet(styles.BUTTON_CSS)
        self.btn_switch.hide()
        btn_layout.addWidget(self.btn_switch)

        layout.addLayout(btn_layout)
