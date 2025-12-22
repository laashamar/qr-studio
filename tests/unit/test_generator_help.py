# tests/test_generator_help.py

import sys
import unittest
from unittest.mock import patch

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication

from src import config
from src.generator import GeneratorTab

# Ensure QApplication exists
app = QApplication.instance() or QApplication(sys.argv)


class TestGeneratorHelp(unittest.TestCase):
    def setUp(self):
        self.widget = GeneratorTab()

    def tearDown(self):
        # Cleanup threadpool to prevent hanging
        self.widget.threadpool.waitForDone(1000)
        self.widget.threadpool.clear()

    # Anchor: generator-help-button-exists
    def test_help_button_exists(self):
        """Verify the help button is created and added to the layout."""
        self.assertTrue(hasattr(self.widget, "help_button"))
        self.assertIsNotNone(self.widget.help_button)
        self.assertEqual(
            self.widget.help_button.toolTip(),
            "Click for help on Error Correction Levels",
        )

    # Anchor: generator-help-open-url
    @patch("src.generator.QDesktopServices.openUrl")
    def test_open_help_file(self, mock_open_url):
        """Verify open_help_file calls QDesktopServices.openUrl with correct path."""
        self.widget.open_help_file()

        expected_url = QUrl.fromLocalFile(str(config.HELP_FILE_PATH))
        mock_open_url.assert_called_once_with(expected_url)

    # Anchor: generator-help-file-exists
    def test_help_file_path_exists(self):
        """Verify the help file actually exists on disk."""
        self.assertTrue(
            config.HELP_FILE_PATH.exists(),
            f"Help file not found at {config.HELP_FILE_PATH}",
        )


if __name__ == "__main__":
    unittest.main()
