# tests/test_generator_help.py

from unittest.mock import patch

import pytest
from PySide6.QtCore import QUrl

from src import config
from src.generator import GeneratorTab


@pytest.fixture
def generator_tab(qtbot):
    """Fixture to create and register the GeneratorTab widget."""
    widget = GeneratorTab()
    qtbot.addWidget(widget)
    return widget


# Anchor: generator-help-button-exists
def test_help_button_exists(generator_tab):
    """Verify the help button is created and added to the layout."""
    assert hasattr(generator_tab, "help_button")
    assert generator_tab.help_button is not None
    assert (
        generator_tab.help_button.toolTip()
        == "Click for help on Error Correction Levels"
    )


# Anchor: generator-help-open-url
def test_open_help_file(generator_tab):
    """Verify open_help_file calls QDesktopServices.openUrl with correct path."""
    with patch("src.generator.QDesktopServices.openUrl") as mock_open_url:
        generator_tab.open_help_file()

        expected_url = QUrl.fromLocalFile(str(config.HELP_FILE_PATH))
        mock_open_url.assert_called_once_with(expected_url)


# Anchor: generator-help-file-exists
def test_help_file_path_exists():
    """Verify the help file actually exists on disk."""
    assert (
        config.HELP_FILE_PATH.exists()
    ), f"Help file not found at {config.HELP_FILE_PATH}"
