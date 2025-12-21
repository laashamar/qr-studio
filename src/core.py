# src/core.py

"""
Core utilities and abstractions for QR Studio.
Contains shared concurrency logic to standardize error handling and signal emission.
"""

import sys
import traceback
from typing import Any, Protocol, runtime_checkable

from PySide6.QtCore import QObject, QRunnable, Signal, Slot


@runtime_checkable
class PremiumProvider(Protocol):
    """
    Interface for premium feature provider.
    Implementations of this protocol reside in the protected .premium package.
    """

    def generate_premium_qr(self, content: str, error_level: str) -> Any:
        """
        Generate a QR code with premium parameters (High/Quartile error correction).
        Returns a Segno QRCode object.
        """
        ...

    def save_premium_file(
        self,
        qr_object: Any,
        file_path: str,
        scale: int,
        border: int,
        dark: str,
        light: str,
    ) -> None:
        """
        Save a QR code to a premium file format (e.g., SVG).
        """
        ...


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
