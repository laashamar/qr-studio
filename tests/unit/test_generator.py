# tests/unit/test_generator.py
from unittest.mock import MagicMock, patch

import pytest

from src import config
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

        assert generator.raw_data == {
            "ssid": "Test",
            "password": "pass",
            "encryption": "WPA",
        }
        # Verify summary display updated
        assert "Ssid: Test" in generator.summary_display.toPlainText()


# Anchor: generator-schedule-preview-text
def test_schedule_preview_refresh_text(generator):
    generator.text_input.setPlainText("Test Content")

    with patch("src.generator.QRGeneratorWorker") as MockWorker:
        with patch.object(generator.threadpool, "start") as mock_start:
            generator.schedule_preview_refresh()
            MockWorker.assert_called_once()
            mock_start.assert_called_once()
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
            with patch.object(generator.threadpool, "start") as mock_start:
                generator.schedule_preview_refresh()
                MockWorker.assert_called_once()
                mock_start.assert_called_once()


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
        # Verify it opens the correct file (error levels)
        args = mock_open.call_args[0]
        assert "tooltip_error.html" in args[0].toString()


def test_open_help_formats_file(generator):
    with patch("PySide6.QtGui.QDesktopServices.openUrl") as mock_open:
        generator.open_help_formats_file()
        mock_open.assert_called_once()
        # Verify it opens the correct file (formats)
        args = mock_open.call_args[0]
        assert "tooltip_formats.html" in args[0].toString()


# Anchor: generator-save-qr
def test_save_qr(generator):
    generator.current_qr = MagicMock()

    # Test saving as PNG (default)
    # Mock pathlib.Path.mkdir to avoid actual filesystem changes
    with patch("pathlib.Path.mkdir") as mock_mkdir:
        with patch("src.generator.QRSaverWorker") as MockWorker:
            with patch.object(generator.threadpool, "start") as mock_start:
                with patch("PySide6.QtWidgets.QMessageBox.information") as mock_msg_box:
                    generator.save_qr()

                    mock_mkdir.assert_called()
                    MockWorker.assert_called_once()
                    mock_start.assert_called_once()

                    # Verify worker initialized with path containing 'png'
                    args = MockWorker.call_args[0]
                    assert "png" in args[1]
                    assert generator.btn_save.isEnabled() is False

                    # Test NO reset after save success
                    # Set some dummy text to verify it persists
                    generator.text_input.setPlainText("Some content")

                    generator.handle_save_success(args[1])
                    mock_msg_box.assert_called_once()

                    # Verify state is PRESERVED
                    assert generator.current_qr is not None
                    assert generator.text_input.toPlainText() == "Some content"
                    # btn_save might be False here because save_qr disabled it
                    # and we didn't trigger the finished signal,
                    # but the important part is that reset_fields didn't clear the data.

                    # Verify type combo is NOT reset
                    # (should stay at whatever it was, default 0)
                    assert generator.type_combo.currentIndex() == 0


def test_save_qr_svg(generator):
    """Test saving QR code as SVG format."""
    generator.current_qr = MagicMock()

    # Set format to SVG (index 1)
    generator.format_combo.setCurrentIndex(1)

    # Mock pathlib.Path.mkdir to avoid actual filesystem changes
    with patch("pathlib.Path.mkdir") as mock_mkdir:
        with patch("src.generator.QRSaverWorker") as MockWorker:
            with patch.object(generator.threadpool, "start") as mock_start:
                # Removed 'as mock_msg_box' to fix F841 unused variable error
                with patch("PySide6.QtWidgets.QMessageBox.information"):
                    generator.save_qr()

                    mock_mkdir.assert_called()
                    MockWorker.assert_called_once()
                    mock_start.assert_called_once()

                    # Verify SAVE_DIR_SVG is used (path should contain svg directory)
                    args = MockWorker.call_args[0]
                    assert str(config.SAVE_DIR_SVG) in args[1]

                    assert generator.btn_save.isEnabled() is False


# --- Phase 4: Composition Method Tests ---


# Anchor: generator-composition-input-area
def test_create_input_area(generator):
    """
    Verify _create_input_area creates expected widgets.
    """
    # Input area is created during init_ui, so widgets should exist
    assert generator.type_combo is not None
    assert generator.content_stack is not None
    assert generator.type_combo is not None
    assert generator.content_stack is not None
    assert generator.text_input is not None
    assert generator.summary_display is not None

    # Verify type combo is populated
    assert generator.type_combo.count() > 0
    assert "Text / URL" in [
        generator.type_combo.itemText(i) for i in range(generator.type_combo.count())
    ]

    # Verify content stack has 2 pages
    assert generator.content_stack.count() == 2


# Anchor: generator-composition-settings-panel
def test_create_settings_panel(generator):
    """
    Verify _create_settings_panel creates expected widgets.
    """
    assert generator.error_combo is not None
    assert generator.help_button is not None
    assert generator.scale_spin is not None
    assert generator.border_spin is not None

    # Verify error combo is populated
    assert generator.error_combo.count() > 0

    # Verify spinbox ranges match config
    from src import config

    assert generator.scale_spin.minimum() == config.QR_SCALE_MIN
    assert generator.scale_spin.maximum() == config.QR_SCALE_MAX
    assert generator.scale_spin.value() == config.QR_SCALE_DEFAULT

    assert generator.border_spin.minimum() == config.QR_BORDER_MIN
    assert generator.border_spin.maximum() == config.QR_BORDER_MAX
    assert generator.border_spin.value() == config.QR_BORDER_DEFAULT

    # Verify format combo
    assert generator.format_combo is not None
    assert generator.format_combo.count() == 2
    assert generator.format_combo.itemText(0) == "PNG"
    assert generator.format_combo.itemText(1) == "SVG"


# Anchor: generator-composition-preview-area
def test_create_preview_area(generator):
    """
    Verify _create_preview_area creates expected widgets.
    """
    assert generator.lbl_preview is not None
    # Text is cleared by on_type_changed() during init, so check size instead
    assert generator.lbl_preview.minimumSize().width() == 300
    assert generator.lbl_preview.minimumSize().height() == 300
    # Verify the label has appropriate styling
    assert "background-color" in generator.lbl_preview.styleSheet()


# Anchor: generator-composition-integration
def test_composition_methods_integration(qtbot):
    """
    Verify composition methods work together in init_ui.
    """
    # Create a new generator to test fresh initialization
    gen = GeneratorTab()
    qtbot.addWidget(gen)

    # Verify all components are present and functional
    assert gen.type_combo is not None
    assert gen.text_input is not None
    assert gen.error_combo is not None
    assert gen.scale_spin is not None
    assert gen.lbl_preview is not None
    assert gen.btn_save is not None

    # Verify initial state
    assert gen.btn_save.isEnabled() is False
    assert gen.content_stack.currentIndex() == 0


def test_summary_display_click(generator):
    """Test that clicking summary display opens dialog."""
    from PySide6.QtCore import QEvent, QPoint, Qt
    from PySide6.QtGui import QMouseEvent

    with patch.object(generator, "open_input_dialog") as mock_open:
        # Simulate click
        event = QMouseEvent(
            QEvent.Type.MouseButtonRelease,
            QPoint(10, 10),
            QPoint(10, 10),  # globalPos
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        generator.eventFilter(generator.summary_display, event)
        mock_open.assert_called_once()


def test_on_save_finished(generator):
    """
    Test that on_save_finished re-enables the save button.
    """
    # Simulate button being disabled (as it would be during save)
    generator.btn_save.setEnabled(False)

    # Call the slot
    generator.on_save_finished()

    # Verify button is re-enabled
    assert generator.btn_save.isEnabled() is True
