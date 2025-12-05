# src/camera/detector.py
"""
Camera detection worker for enumerating available cameras.

Responsible for discovering video input devices without triggering hardware
(e.g., camera LED lights). Uses Qt Multimedia API for OS-level device queries.
"""

from PySide6.QtCore import Signal
from PySide6.QtMultimedia import QMediaDevices

from src.core import BaseWorkerSignals, SafeRunnable
from src.logging_service import QRLogger


class CameraDetectorWorkerSignals(BaseWorkerSignals):
    """
    Signals for the CameraDetectorWorker.
    """

    result = Signal(list)


class CameraDetectorWorker(SafeRunnable):
    """
    Worker thread to enumerate available cameras using Qt Multimedia.

    This provides actual device names and avoids triggering the camera hardware light.
    Returns a list of (display_name, index) tuples for available cameras.
    """

    def __init__(self):
        super().__init__()
        self.signals = CameraDetectorWorkerSignals()
        self.logger = QRLogger()

    def work(self):
        """
        Queries the OS for video input devices via QMediaDevices.

        Returns a list of (display_name, index) for available cameras.
        The index corresponds to OpenCV's camera enumeration (0, 1, 2...).
        """
        self.logger.info("[DEVICE PROBE] Requesting camera list from OS via Qt...")
        available_cameras = []

        try:
            # QMediaDevices.videoInputs() returns a list of QCameraDevice objects
            # independent of active hardware connection.
            cameras = QMediaDevices.videoInputs()

            for i, camera_device in enumerate(cameras):
                # .description() gives the friendly OS name (e.g. "Logitech Brio")
                description = camera_device.description()

                # We construct a display string with the name and index.
                # Assumption: Qt list order corresponds to OpenCV indices (0, 1, 2...).
                # This is standard behavior on Windows/Linux.
                display_name = f"{description} (Camera {i})"

                available_cameras.append((display_name, i))

        except Exception as e:
            self.logger.error(f"Error listing cameras via Qt: {e}")
            # Even if empty, we emit the list so the UI can handle the
            # 'No cameras' state

        # Log the result
        self.logger.info(
            f"[DEVICE PROBE] Found {len(available_cameras)} devices: "
            f"{available_cameras}"
        )
        self.signals.result.emit(available_cameras)
