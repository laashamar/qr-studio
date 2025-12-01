# tests/unit/test_diagnostics.py

"""
Unit tests for CameraErrorWidget.
Tests diagnostic UI widget initialization and state.
"""

from src.camera.diagnostics import CameraErrorWidget


# Anchor: diagnostics-widget-init
def test_camera_error_widget_initialization(qtbot):
    """
    Verify that CameraErrorWidget initializes with correct default state.
    """
    widget = CameraErrorWidget()
    qtbot.addWidget(widget)
    widget.show()  # Need to show parent widget for child visibility

    # Verify initial state
    assert widget.msg_label.text() == "Camera Error"
    assert widget.btn_diagnose.isVisible() is True
    assert widget.btn_switch.isVisible() is False
    assert widget.spinner.isVisible() is False


# Anchor: diagnostics-widget-spinner
def test_camera_error_widget_spinner_toggle(qtbot):
    """
    Test that spinner can be shown and hidden.
    """
    widget = CameraErrorWidget()
    qtbot.addWidget(widget)
    widget.show()  # Need to show parent widget for child visibility

    assert widget.spinner.isVisible() is False

    widget.spinner.show()
    assert widget.spinner.isVisible() is True

    widget.spinner.hide()
    assert widget.spinner.isVisible() is False


# Anchor: diagnostics-widget-message
def test_camera_error_widget_message_update(qtbot):
    """
    Test that error message can be updated dynamically.
    """
    widget = CameraErrorWidget()
    qtbot.addWidget(widget)

    widget.msg_label.setText("Custom error message")
    assert widget.msg_label.text() == "Custom error message"


# Anchor: diagnostics-widget-switch-button
def test_camera_error_widget_switch_button(qtbot):
    """
    Test that switch button can be shown and configured.
    """
    widget = CameraErrorWidget()
    qtbot.addWidget(widget)
    widget.show()  # Need to show parent widget for child visibility

    assert widget.btn_switch.isVisible() is False

    widget.btn_switch.setText("Switch to Camera 1")
    widget.btn_switch.show()

    assert widget.btn_switch.isVisible() is True
    assert widget.btn_switch.text() == "Switch to Camera 1"
