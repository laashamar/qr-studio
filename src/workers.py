# src/workers.py

"""Background workers for QR code operations.
Handles CPU-bound generation and I/O-bound saving tasks asynchronously
to prevent freezing the main GUI thread.
"""

import io

import cv2
import segno
from PySide6.QtCore import Signal
from PySide6.QtGui import QImage

from src import config, styles
from src.camera.stream import CameraStream  # UPDATED IMPORT
from src.core import BaseWorkerSignals, SafeRunnable
from src.logging_service import QRLogger


class WorkerSignals(BaseWorkerSignals):
    """Defines the signals available from a running worker thread."""

    result = Signal(object)


class QRGeneratorWorker(SafeRunnable):
    """Worker thread for generating QR codes without blocking the UI."""

    def __init__(self, content: str, error_level: str, scale: int, border: int):
        super().__init__()
        self.content = content
        self.error_level = error_level
        self.scale = scale
        self.border = border
        self.signals = WorkerSignals()

    def work(self):
        """Executes the QR generation logic using Segno."""
        if self.error_level in ("Q", "H"):
            # Premium Feature: High Error Correction
            from src.services.feature_manager import get_feature_manager

            provider = get_feature_manager().get_provider()
            if not provider:
                # Should be caught by UI, but safety result
                raise RuntimeError(
                    "Premium features (High Error Correction) are not active."
                )

            qr = provider.generate_premium_qr(self.content, self.error_level)

        else:
            # Standard/Free Feature: Low/Medium Error Correction
            qr = segno.make(self.content, error=self.error_level)
            # Ensure we didn't accidentally get Q/H
            # (though segno defaults to L/M usually)
            if qr.error in ("Q", "H"):
                # Fallback if somehow triggered? Segno determines optimized level.
                # Enforce strict policy if needed.
                pass

        # Render to memory buffer as PNG for UI preview
        buff = io.BytesIO()
        qr.save(
            buff,
            kind="png",
            scale=self.scale,
            border=self.border,
            dark=styles.QR_COLOR_DARK,
            light=styles.QR_COLOR_LIGHT,
        )
        buff.seek(0)
        data = buff.getvalue()

        # Return both the binary data (for preview) and the object (for saving)
        self.signals.result.emit((data, qr))


class QRSaverWorker(SafeRunnable):
    """Worker thread for saving QR codes to disk (I/O operation).
    Supports both free formats (PNG) and premium formats (SVG) when activated.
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
        """Executes the file save operation.
        Checks for premium format handlers (e.g., SVG) if needed.
        """
        # Determine format from file extension
        file_extension = self.file_path.split(".")[-1].lower()

        # Check if this is a premium format that needs special handling
        if file_extension == "svg":
            # Premium Feature: SVG Export
            from src.services.feature_manager import get_feature_manager

            provider = get_feature_manager().get_provider()
            if provider:
                provider.save_premium_file(
                    self.qr_object,
                    self.file_path,
                    self.scale,
                    self.border,
                    dark=styles.QR_COLOR_DARK,
                    light=styles.QR_COLOR_LIGHT,
                )
                self.signals.result.emit(self.file_path)
                return
            else:
                # Premium not active -> Do nothing or fail silently (UI handles disable)
                pass

        # Default save operation (works for PNG and other formats)
        self.qr_object.save(
            self.file_path,
            scale=self.scale,
            border=self.border,
            dark=styles.QR_COLOR_DARK,
            light=styles.QR_COLOR_LIGHT,
        )
        self.signals.result.emit(self.file_path)


class ImageProcessingWorker(SafeRunnable):
    """Worker thread for loading and processing image files asynchronously.
    Handles image loading and QR code detection without blocking the UI.
    """

    def __init__(self, file_path: str):
        super().__init__()
        self.file_path = file_path
        self.signals = WorkerSignals()

    def work(self):
        """Loads the image, detects QR code, and returns the results.
        Result is a dict with image (QImage), qr_data, and error fields.
        """

        # Load image
        img = cv2.imread(self.file_path)
        if img is None:
            self.signals.result.emit(
                {"image": None, "qr_data": None, "error": "Could not load image."}
            )
            return

        # Detect QR Code
        detector = cv2.QRCodeDetector()
        data, bbox, _ = detector.detectAndDecode(img)

        # Convert BGR (OpenCV) -> RGB (Qt) and create QImage
        # Copy the image to ensure data ownership is transferred safely
        # (QImage from buffer shares memory by default)
        rgb_frame = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qt_image = QImage(
            rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888
        ).copy()

        # Return results
        result = {
            "image": qt_image,
            "qr_data": data if data else None,
            "error": None,
        }
        self.signals.result.emit(result)


class CameraDiagnosticWorker(SafeRunnable):
    """Worker thread to probe for available camera indices using CameraStream."""

    def __init__(self):
        super().__init__()
        self.signals = WorkerSignals()
        self.logger = QRLogger()

    def work(self):
        """Iterates through camera indices and attempts to initialize CameraStream.
        Returns a dictionary of available cameras and their properties.
        """
        results = {}
        max_index = config.MAX_CAMERA_INDEX_CHECK

        self.logger.info(f"[DIAGNOSTICS] Starting probe. Max Index: {max_index}")
        self.logger.info(
            f"[DIAGNOSTICS] Config: Resolution={config.CAMERA_DEFAULT_WIDTH}x"
            f"{config.CAMERA_DEFAULT_HEIGHT}"
        )

        for i in range(max_index + 1):
            try:
                # Use the CameraStream class for hardware probing
                stream = CameraStream(i)
                if stream.is_opened():
                    # Attempt to read a frame to confirm it's working
                    ret, _ = stream.read()
                    if ret:
                        results[i] = {
                            "available": True,
                            "backend": (
                                "CAP_DSHOW"
                                if config.CAMERA_BACKEND == cv2.CAP_DSHOW
                                else "CAP_ANY"
                            ),
                            "resolution": (
                                config.CAMERA_DEFAULT_WIDTH,
                                config.CAMERA_DEFAULT_HEIGHT,
                            ),
                        }
                    stream.stop()
                else:
                    stream.stop()
            except (cv2.error, RuntimeError) as e:
                self.logger.warning(f"[DIAGNOSTICS] Error probing index {i}: {e}")
            except Exception as e:
                self.logger.warning(f"[DIAGNOSTICS] Unexpected error on index {i}: {e}")

        self.logger.info(f"[DIAGNOSTICS] Probe complete. Results: {results}")
        self.signals.result.emit(results)
