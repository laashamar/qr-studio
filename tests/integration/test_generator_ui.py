# tests/integration/test_generator_ui.py

"""
Integration tests for the Generator Tab.
Simulates user interaction and checks UI state updates.
"""

from src.generator import GeneratorTab


def test_initial_state(qtbot):
    """Verify initial state of UI controls."""
    widget = GeneratorTab()
    qtbot.addWidget(widget)

    assert widget.text_input.text() == ""
    assert widget.btn_save.isEnabled() is False
    assert widget.current_qr is None


def test_input_triggers_preview_refresh(qtbot):
    """
    Simulate typing text and verify that the preview update logic triggers.
    Note: Since generation is threaded, we rely on the state change or specific signal.
    """
    widget = GeneratorTab()
    qtbot.addWidget(widget)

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

    widget.text_input.setText("Some Data")

    # Wait for valid state
    qtbot.waitUntil(lambda: widget.btn_save.isEnabled(), timeout=2000)

    # Clear input
    widget.text_input.clear()

    # Verify reset
    assert widget.btn_save.isEnabled() is False
    assert widget.current_qr is None
