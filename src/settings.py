# src/settings.py
"""
Global settings and configuration loading for the application.
"""

from typing import List

from PySide6.QtCore import QSettings

from src import config


class SettingsManager:
    """Manages application settings using QSettings.
    Handles persistence for first-run status and country code preferences.
    """

    def __init__(self):
        # Organization and Application names are used by QSettings to locate the store
        self.settings = QSettings("QRStudio", "QRStudioApp")

    def is_first_run(self) -> bool:
        """Check if this is the first time the application is run."""
        # We check if the 'setup_completed' key exists and is True
        return not self.settings.value("setup_completed", False, type=bool)

    def set_setup_completed(self):
        """Mark the first-run setup as completed."""
        self.settings.setValue("setup_completed", True)

    def get_country_codes(self) -> List[str]:
        """Retrieve the list of enabled country codes.
        Returns the default list from config if not set.
        """
        codes = self.settings.value("country_codes")
        if not codes:
            return config.COUNTRY_CODES
        return codes

    def set_country_codes(self, codes: List[str]):
        """Save the list of enabled country codes."""
        self.settings.setValue("country_codes", codes)

    def get_default_country(self) -> str:
        """Retrieve the default selected country."""
        return self.settings.value("default_country", config.COUNTRY_CODES[0], type=str)

    def set_default_country(self, code: str):
        """Save the default selected country."""
        self.settings.setValue("default_country", code)

    def clear_all(self):
        """Clear all settings (useful for testing/resetting)."""
        self.settings.clear()

    def get_known_cameras(self) -> list:
        """Retrieve the list of previously detected cameras.
        Returns: A list of tuples [(name, index), ...].
        """
        data = self.settings.value("known_cameras", [])
        # Ensure data integrity and correct types (QSettings might return strings)
        if isinstance(data, list):
            # Filter out malformed entries and cast index to int
            return [
                (str(item[0]), int(item[1]))
                for item in data
                if isinstance(item, (list, tuple)) and len(item) >= 2
            ]
        return []

    def set_known_cameras(self, cameras: list):
        """Save the list of cameras to persistent storage."""
        self.settings.setValue("known_cameras", cameras)

    def get_last_used_camera_index(self) -> int:
        """Retrieve the index of the last successfully used camera."""
        return int(
            self.settings.value("last_camera_index", config.DEFAULT_CAMERA_INDEX)
        )

    def set_last_used_camera_index(self, index: int):
        """Save the currently active camera index."""
        self.settings.setValue("last_camera_index", index)
