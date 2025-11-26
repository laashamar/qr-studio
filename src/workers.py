# src/workers.py

"""
Background workers for QR code operations.
Handles CPU-bound generation and I/O-bound saving tasks asynchronously
to prevent freezing the main GUI thread.
"""

import io

import segno
from PySide6.QtCore import Signal

from src import config
from src.core import BaseWorkerSignals, SafeRunnable


class WorkerSignals(BaseWorkerSignals):
    """
    Defines the signals available from a running worker thread.
    """

    result = Signal(object)


class QRGeneratorWorker(SafeRunnable):
    """
    Worker thread for generating QR codes without blocking the UI.
    """

    def __init__(self, content: str, error_level: str, scale: int, border: int):
        super().__init__()
        self.content = content
        self.error_level = error_level
        self.scale = scale
        self.border = border
        self.signals = WorkerSignals()

    def work(self):
        """
        Executes the QR generation logic using Segno.
        """
        # Generate QR code object
        qr = segno.make(self.content, error=self.error_level)

        # Render to memory buffer as PNG for UI preview
        buff = io.BytesIO()
        qr.save(
            buff,
            kind="png",
            scale=self.scale,
            border=self.border,
            dark=config.QR_COLOR_DARK,
            light=config.QR_COLOR_LIGHT,
        )
        buff.seek(0)
        data = buff.getvalue()

        # Return both the binary data (for preview) and the object (for saving)
        self.signals.result.emit((data, qr))


class QRSaverWorker(SafeRunnable):
    """
    Worker thread for saving QR codes to disk (I/O operation).
    """

    def __init__(
        self, qr_object: segno.QRCode, file_path: str, scale: int, border: int
    ):
        super().__init__()
        self.qr_object = qr_object
        self.file_path = file_path
        self.scale = scale
        self.border = border
        self.signals = WorkerSignals()

    def work(self):
        """
        Executes the file save operation.
        """
        self.qr_object.save(
            self.file_path,
            scale=self.scale,
            border=self.border,
            dark=config.QR_COLOR_DARK,
            light=config.QR_COLOR_LIGHT,
        )
        self.signals.result.emit(self.file_path)
