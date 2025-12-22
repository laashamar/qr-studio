# tests/integration/test_generator_ui.py

"""
Integration tests for the Generator Tab.
Simulates user interaction and checks UI state updates.
"""

from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog

from src.generator import GeneratorTab


def test_initial_state(qtbot):
    """Verify initial state of UI controls."""
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    widget.show()

    # Ensure Text / URL is selected
    index = widget.type_combo.findText("Text / URL")
    widget.type_combo.setCurrentIndex(index)

    assert widget.text_input.toPlainText() == ""
    assert widget.btn_save.isEnabled() is False
    assert widget.current_qr is None
    assert widget.type_combo.currentText() == "Text / URL"
    assert widget.text_input.isVisible() is True
    assert widget.text_input.isVisible() is True
    assert widget.summary_display.isVisible() is False


def test_input_triggers_preview_refresh(qtbot):
    """
    Simulate typing text and verify that the preview update logic triggers.
    Note: Since generation is threaded, we rely on the state change or specific signal.
    """
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    widget.show()

    # Ensure Text / URL is selected
    index = widget.type_combo.findText("Text / URL")
    widget.type_combo.setCurrentIndex(index)

    # Identify widgets
    line_edit = widget.text_input
    save_btn = widget.btn_save

    # Simulate typing "Hello World"
    qtbot.keyClicks(line_edit, "Hello World")

    # The generation is async via QThreadPool.
    # We wait until the save button becomes enabled, indicating generation finished.
    def check_save_enabled():
        assert save_btn.isEnabled() is True

    qtbot.waitUntil(check_save_enabled, timeout=3000)

    # Verify internal state updated
    assert widget.current_qr is not None
    assert widget.lbl_preview.pixmap() is not None
    assert not widget.lbl_preview.pixmap().isNull()


def test_empty_input_clears_preview(qtbot):
    """Verify that clearing text disables the save button."""
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    widget.show()

    widget.text_input.setPlainText("Some Data")

    # Wait for valid state
    qtbot.waitUntil(lambda: widget.btn_save.isEnabled(), timeout=2000)

    # Clear input
    widget.text_input.clear()

    # Verify reset
    assert widget.btn_save.isEnabled() is False
    assert widget.current_qr is None


def test_type_change_updates_ui(qtbot):
    """Verify that changing QR type updates the UI visibility."""
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    widget.show()

    # Mock open_input_dialog to prevent blocking
    with patch.object(widget, "open_input_dialog") as mock_dialog:
        # Switch to Email (free feature with dialog)
        index = widget.type_combo.findText("E-mail")
        widget.type_combo.setCurrentIndex(index)

        assert widget.content_stack.currentIndex() == 1
        assert widget.content_stack.currentIndex() == 1
        assert widget.summary_display.isVisible() is True
        # Ensure dialog was triggered
        mock_dialog.assert_called_once()

        # Switch back to Text
        index = widget.type_combo.findText("Text / URL")
        widget.type_combo.setCurrentIndex(index)

        assert widget.content_stack.currentIndex() == 0
        assert widget.text_input.isVisible() is True


def test_dialog_interaction(qtbot):
    """Verify that clicking edit opens dialog and updates summary."""
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    widget.show()

    # Mock the dialog execution BEFORE triggering the type change
    with patch("src.dialogs.EmailDialog") as MockDialog:
        mock_instance = MockDialog.return_value
        mock_instance.exec.return_value = QDialog.Accepted
        mock_instance.get_data.return_value = {
            "email": "test@example.com",
            "subject": "Test Subject",
            "body": "Test Body",
        }

        # Switch to Email (triggers dialog automatically)
        index = widget.type_combo.findText("E-mail")
        widget.type_combo.setCurrentIndex(index)

        # Verify preview generation triggered (save button enabled)
        qtbot.waitUntil(lambda: widget.btn_save.isEnabled(), timeout=3000)
        assert widget.current_qr is not None

        # Click edit button (should trigger dialog again)
        # Click summary display (should trigger dialog again)
        qtbot.mouseClick(widget.summary_display, Qt.MouseButton.LeftButton)
        assert mock_instance.exec.call_count == 2
