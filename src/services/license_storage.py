# src/services/license_storage.py
"""
Service for handling local storage and retrieval of license keys.
"""

from pathlib import Path

LICENSE_FILE_NAME = ".license"


def get_license_file_path() -> Path:
    """Returns the path to the license file in the user's home directory."""
    return Path.home() / "QR_Studio" / LICENSE_FILE_NAME


def get_license_key() -> str:
    """Retrieve the license key from the local license file.
    Returns empty string if file doesn't exist or error occurs.
    """
    license_path = get_license_file_path()
    if not license_path.exists():
        return ""

    try:
        return license_path.read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def set_license_key(key: str) -> bool:
    """Save the license key to the local license file.
    Returns True if successful, False otherwise.
    """
    license_path = get_license_file_path()
    try:
        license_path.parent.mkdir(parents=True, exist_ok=True)
        license_path.write_text(key, encoding="utf-8")
        return True
    except Exception:
        return False
