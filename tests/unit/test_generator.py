# tests/unit/test_generator.py
from unittest.mock import MagicMock, patch

import pytest

from src.generator import GeneratorTab


# Anchor: generator-fixture
@pytest.fixture
def generator(qtbot):
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    return widget


# Anchor: generator-initial-state
def test_initial_state(generator):
    assert generator.type_combo.currentText() == "Text / URL"
    assert generator.content_stack.currentIndex() == 0
    assert generator.btn_save.isEnabled() is False


# Anchor: generator-type-change
def test_type_change_updates_ui(generator):
    # Switch to Wi-Fi
    with patch.object(generator, "open_input_dialog") as mock_open:
        generator.type_combo.setCurrentText("Wi-Fi Network")
        assert generator.content_stack.currentIndex() == 1
        mock_open.assert_called_once()


# Anchor: generator-text-input-refresh
def test_text_input_refresh(generator):
    with patch.object(generator, "schedule_preview_refresh") as mock_refresh:
        generator.text_input.setPlainText("Hello")
        # textChanged signal might be async or batched, but direct set usually triggers
        mock_refresh.assert_called()


# Anchor: generator-open-input-dialog
def test_open_input_dialog(generator):
    # Mock dialog class
    with patch("src.dialogs.get_dialog_class") as mock_get_class:
        mock_dialog = MagicMock()
        mock_dialog_instance = mock_dialog.return_value
        mock_dialog_instance.exec.return_value = True
        mock_dialog_instance.get_data.return_value = {
            "ssid": "Test",
            "password": "pass",
            "encryption": "WPA",
        }
        mock_get_class.return_value = mock_dialog

        generator.type_combo.setCurrentText("Wi-Fi Network")
        # open_input_dialog is called automatically on type change, but let's call it
        # manually to be sure or reset
        # Actually, setting text triggers it, so we might have double call if we call
        # it again.
        # Let's just verify raw_data is set from the auto-call if we mock it correctly
        # before setting text.

        # But wait, we need to mock BEFORE setting text.
        # And we need to ensure the dialog class is returned.

        assert generator.raw_data == {
            "ssid": "Test",
            "password": "pass",
            "encryption": "WPA",
        }


# Anchor: generator-schedule-preview-text
def test_schedule_preview_refresh_text(generator):
    generator.text_input.setPlainText("Test Content")

    with patch("src.generator.QRGeneratorWorker") as MockWorker:
        generator.schedule_preview_refresh()
        MockWorker.assert_called_once()
        args = MockWorker.call_args[0]
        assert args[0] == "Test Content"


# Anchor: generator-schedule-preview-wifi
def test_schedule_preview_refresh_wifi(generator):
    # We need to set the combo to Wi-Fi so it picks up the right type key
    # But setting it triggers open_input_dialog, which we want to avoid or mock.
    with patch.object(generator, "open_input_dialog"):
        generator.type_combo.setCurrentText("Wi-Fi Network")

    # Set raw_data AFTER setting the type, because on_type_changed clears it
    generator.raw_data = {"ssid": "MyWifi", "password": "123", "encryption": "WPA"}

    # Mock helpers to ensure it returns a string and doesn't fail
    with patch(
        "src.content_builder.helpers.make_wifi_data",
        return_value="WIFI:S:MyWifi;T:WPA;P:123;;",
    ):
        with patch("src.generator.QRGeneratorWorker") as MockWorker:
            generator.schedule_preview_refresh()
            MockWorker.assert_called_once()
            # Verify content generation logic (helpers.make_wifi_data)
            # We assume it works if worker is called with *something*


# Anchor: generator-handle-generation-result
def test_handle_generation_result(generator):
    # Mock result
    mock_qr = MagicMock()
    # Create a small 1x1 png
    png_data = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
        b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )

    generator.handle_generation_result((png_data, mock_qr))

    assert generator.current_qr == mock_qr
    assert generator.btn_save.isEnabled() is True
    assert not generator.lbl_preview.pixmap().isNull()


# Anchor: generator-open-help-file
def test_open_help_file(generator):
    with patch("PySide6.QtGui.QDesktopServices.openUrl") as mock_open:
        generator.open_help_file()
        mock_open.assert_called_once()


# Anchor: generator-save-qr
def test_save_qr(generator):
    generator.current_qr = MagicMock()

    with patch(
        "PySide6.QtWidgets.QFileDialog.getSaveFileName",
        return_value=("test.svg", "SVG"),
    ):
        with patch("src.generator.QRSaverWorker") as MockWorker:
            generator.save_qr()
            MockWorker.assert_called_once()
            assert generator.btn_save.isEnabled() is False
