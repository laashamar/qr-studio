# tests/unit/test_generator_extra.py
from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QImage

from src.generator import GeneratorTab


@pytest.fixture
def gen_widget(qtbot):
    w = GeneratorTab()
    qtbot.addWidget(w)
    yield w
    # Ensure threadpool is cleaned up
    w.threadpool.waitForDone(1000)
    w.threadpool.clear()


def make_png_bytes(width=1000, height=1000):
    img = QImage(width, height, QImage.Format.Format_ARGB32)
    # Fill white
    img.fill(0xFFFFFFFF)
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    buf.close()
    return ba.data()


def test_schedule_preview_refresh_email_fallback(gen_widget):
    # Switch to Email type
    with patch.object(gen_widget, "open_input_dialog"):
        gen_widget.type_combo.setCurrentText("E-mail")

    gen_widget.raw_data = {"email": "a@b.com", "subject": "s", "body": "b"}

    # Force helpers to raise AttributeError so fallback path is used
    with patch(
        "src.content_builder.helpers.make_make_email_data", side_effect=AttributeError()
    ):
        with patch("src.generator.QRGeneratorWorker") as MockWorker:
            gen_widget.schedule_preview_refresh()
            # Expect content fallback to mailto:
            called_args = MockWorker.call_args[0]
            assert called_args[0].startswith("mailto:a@b.com")


def test_schedule_preview_refresh_vcard_triggers_worker(gen_widget):
    # Find vCard in combo box
    vcard_text = None
    for i in range(gen_widget.type_combo.count()):
        text = gen_widget.type_combo.itemText(i)
        if "vcard" in text.lower():
            vcard_text = text
            break

    if not vcard_text:
        pytest.skip("vCard type not found in combo box")

    # Skip if locked (premium feature)
    # Note: Lock mechanism tested in test_locked_type_shows_activation_dialog
    if vcard_text.startswith("🔒"):
        pytest.skip("vCard is a premium feature - lock mechanism tested separately")

    # Remove lock emoji if present for setting text
    vcard_text = vcard_text.replace("🔒 ", "")

    with patch.object(gen_widget, "open_input_dialog"):
        gen_widget.type_combo.setCurrentText(vcard_text)
    gen_widget.raw_data = {"name": "Ada", "email": "a@b.com", "phone": "123"}

    with patch(
        "src.content_builder.helpers.make_vcard_data", return_value="VCARD:DUMMY"
    ):
        with patch("src.generator.QRGeneratorWorker") as MockWorker:
            gen_widget.schedule_preview_refresh()
            MockWorker.assert_called_once()


def test_schedule_preview_refresh_no_content_resets_ui(gen_widget):
    gen_widget.type_combo.setCurrentText("Text / URL")
    gen_widget.text_input.setPlainText("")
    gen_widget.schedule_preview_refresh()

    assert gen_widget.btn_save.isEnabled() is False
    assert gen_widget.current_qr is None
    # QLabel may clear text when setting pixmap; assert no pixmap and disabled
    assert gen_widget.lbl_preview.pixmap().isNull()


def test_handle_worker_error_updates_label(gen_widget):
    gen_widget.handle_worker_error((RuntimeError, "boom", "tb"))
    assert gen_widget.lbl_preview.text().startswith("Error: boom")


def test_handle_generation_result_scales_large_image(gen_widget):
    # Make a large PNG so scaling branch executes
    png = make_png_bytes(1000, 1000)
    mock_qr = MagicMock()
    gen_widget.handle_generation_result((png, mock_qr))

    assert gen_widget.current_qr is mock_qr
    assert gen_widget.btn_save.isEnabled() is True
    assert gen_widget.lbl_preview.pixmap() is not None


def test_save_qr_reenables_button_on_finished(gen_widget):
    # Prepare state as if a QR is ready
    gen_widget.current_qr = MagicMock()

    class _Sig:
        def __init__(self):
            self._cbs = []

        def connect(self, cb):
            self._cbs.append(cb)

        def emit(self, *a, **k):
            for cb in list(self._cbs):
                cb(*a, **k)

    class _Signals:
        def __init__(self):
            self.result = _Sig()
            self.error = _Sig()
            self.finished = _Sig()

    instances = []

    class _Worker:
        def __init__(self, *a, **k):
            self.signals = _Signals()
            instances.append(self)

    with patch(
        "PySide6.QtWidgets.QFileDialog.getSaveFileName", return_value=("out.svg", "SVG")
    ):
        with patch("src.generator.QRSaverWorker", new=_Worker):
            # Avoid QRunnable type requirement by patching threadpool.start
            with patch.object(gen_widget.threadpool, "start"):
                gen_widget.btn_save.setEnabled(True)
                gen_widget.save_qr()
                # Button should be disabled while saving
                assert gen_widget.btn_save.isEnabled() is False
                # Emit finished to trigger re-enable lambda
                assert len(instances) == 1
                instances[0].signals.finished.emit()
                assert gen_widget.btn_save.isEnabled() is True
