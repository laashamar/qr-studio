# tests/unit/test_core.py
from PySide6.QtCore import QObject

from src.core import SafeRunnable


class _Probe(QObject):
    def __init__(self):
        super().__init__()
        self.finished = 0
        self.errors = []

    def on_finished(self):
        self.finished += 1

    def on_error(self, payload):
        self.errors.append(payload)


def test_saferunnable_success(qtbot):
    class Good(SafeRunnable):
        def __init__(self):
            super().__init__()
            # use default BaseWorkerSignals already set in SafeRunnable

        def work(self):
            return None

    probe = _Probe()
    g = Good()
    g.signals.finished.connect(probe.on_finished)
    g.signals.error.connect(probe.on_error)

    g.run()

    assert probe.finished == 1
    assert probe.errors == []


def test_saferunnable_error_emits_error_tuple_and_finishes(qtbot):
    class Bad(SafeRunnable):
        def __init__(self):
            super().__init__()

        def work(self):
            raise ValueError("boom")

    probe = _Probe()
    b = Bad()
    b.signals.finished.connect(probe.on_finished)
    b.signals.error.connect(probe.on_error)

    b.run()

    assert probe.finished == 1
    assert len(probe.errors) == 1
    exctype, value, tb = probe.errors[0]
    assert exctype is ValueError
    assert str(value) == "boom"
    assert isinstance(tb, str) and "ValueError" in tb
