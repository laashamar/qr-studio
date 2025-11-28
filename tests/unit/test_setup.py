# tests/unit/test_setup.py


from src.dialogs import SetupDialog
from src.settings import SettingsManager


def test_settings_manager(qtbot):
    """Test SettingsManager persistence logic (mocked)."""
    # We need to ensure QSettings doesn't actually write to system registry during tests
    # Pytest-qt handles QApplication, but QSettings might persist.
    # We can use a temporary file-based QSettings or mock it.
    # For simplicity, let's trust QSettings works and just test our wrapper logic
    # by using a custom scope/org for tests.

    settings = SettingsManager()
    # Override internal settings object to be safe/isolated
    from PySide6.QtCore import QSettings

    settings.settings = QSettings(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, "QRStudioTest", "TestApp"
    )
    settings.clear_all()

    assert settings.is_first_run() is True

    settings.set_setup_completed()
    assert settings.is_first_run() is False

    # Test country codes
    default_codes = settings.get_country_codes()
    assert len(default_codes) > 0  # Should fallback to config default

    new_codes = ["NO (+47)", "SE (+46)"]
    settings.set_country_codes(new_codes)
    assert settings.get_country_codes() == new_codes

    # Test default country
    settings.set_default_country("NO (+47)")
    assert settings.get_default_country() == "NO (+47)"

    settings.clear_all()


def test_setup_dialog_defaults(qtbot):
    """Test that SetupDialog initializes with correct defaults."""
    dialog = SetupDialog()
    qtbot.addWidget(dialog)

    # Check that residence combo is populated
    assert dialog.combo_residence.count() > 100  # Should have all countries

    # Check that additional list is populated but disabled
    assert dialog.list_additional.count() > 100
    assert dialog.list_additional.isEnabled() is False
    assert dialog.chk_need_more.isChecked() is False


def test_setup_dialog_interaction(qtbot):
    """Test interaction with SetupDialog."""
    dialog = SetupDialog()
    qtbot.addWidget(dialog)

    # Select a country
    # Note: The combo box uses "Region (+Code)" format, e.g. "NO (+47)"
    # We need to make sure "NO (+47)" is actually in the list.
    # Since we use phonenumbers, it should be there.
    idx = dialog.combo_residence.findText("NO (+47)")
    if idx != -1:
        dialog.combo_residence.setCurrentIndex(idx)
    else:
        # Fallback if NO is not found (unlikely with full list)
        dialog.combo_residence.setCurrentIndex(0)

    # Enable additional countries
    dialog.chk_need_more.setChecked(True)
    assert dialog.list_additional.isEnabled() is True

    # Select additional countries
    # Find items
    from PySide6.QtCore import Qt

    items = dialog.list_additional.findItems("SE (+46)", Qt.MatchFlag.MatchExactly)

    assert len(items) > 0
    items[0].setSelected(True)

    # Verify data
    data = dialog.get_data()
    # If NO (+47) was found, it should be the default.
    # If not, it will be whatever was at index 0.
    # Let's assume NO (+47) exists for now, or check what we set.
    assert data["default_country"] == dialog.combo_residence.currentText()
    assert dialog.combo_residence.currentText() in data["country_codes"]
    assert "SE (+46)" in data["country_codes"]
