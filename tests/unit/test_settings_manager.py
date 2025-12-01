# tests/unit/test_settings_manager.py
from PySide6.QtCore import QSettings

from src.settings import SettingsManager


def _isolated_settings():
    s = SettingsManager()
    s.settings = QSettings(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        "QRStudioTest",
        "TestApp2",
    )
    s.clear_all()
    return s


def test_known_cameras_roundtrip_and_sanitization(tmp_path):
    s = _isolated_settings()

    # Mixed valid/invalid entries; indices as strings should be cast to int
    data = [
        ("Cam A", 0),
        ["Cam B", "1"],
        ("BadTupleTooShort",),
        "not a tuple",
        ["Cam C", 2, "extra"],
    ]
    s.set_known_cameras(data)

    result = s.get_known_cameras()
    assert ("Cam A", 0) in result
    assert ("Cam B", 1) in result
    assert ("Cam C", 2) in result
    # Bad entries filtered
    assert all(isinstance(x, tuple) and len(x) == 2 for x in result)


def test_last_used_camera_index_default_and_set():
    s = _isolated_settings()
    # Default falls back to config
    default_idx = s.get_last_used_camera_index()
    assert isinstance(default_idx, int)

    s.set_last_used_camera_index(3)
    assert s.get_last_used_camera_index() == 3
