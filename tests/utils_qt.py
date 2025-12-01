# tests/utils_qt.py

import weakref

from PySide6.QtCore import QCoreApplication


def manage_widget_lifecycle(qtbot, widget):
    """
    Register widget with qtbot, then schedule proper teardown:
    - deleteLater
    - process events
    Returns a weakref for later collection checks.
    """
    qtbot.addWidget(widget)
    wref = weakref.ref(widget)
    widget.deleteLater()
    QCoreApplication.processEvents()
    return wref
