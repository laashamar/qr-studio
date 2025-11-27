# src/core.py

"""
Core utilities and abstractions for QR Studio.
Contains shared concurrency logic to standardize error handling and signal emission.
"""

import sys
import traceback

from PySide6.QtCore import QObject, QRunnable, Signal, Slot


class BaseWorkerSignals(QObject):
    """
    Base class for worker signals.
    Ensures all workers have standard 'finished' and 'error' signals.
    """

    finished = Signal()
    error = Signal(tuple)


class SafeRunnable(QRunnable):
    """
    A QRunnable wrapper that standardizes error handling.
    Subclasses must implement the 'work' method.
    """

    def __init__(self):
        super().__init__()
        # Subclasses should assign a concrete Signals instance here
        self.signals = BaseWorkerSignals()

    @Slot()
    def run(self):
        """
        Executes the work method within a safe try/except block.
        """
        try:
            self.work()
        except Exception:
            exctype, value = sys.exc_info()[:2]
            self.signals.error.emit((exctype, value, traceback.format_exc()))
        finally:
            self.signals.finished.emit()

    def work(self):
        """
        The actual logic to be executed.
        Must be implemented by subclasses.
        """
        raise NotImplementedError("Subclasses must implement the 'work' method.")
