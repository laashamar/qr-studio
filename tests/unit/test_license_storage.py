# tests/unit/test_license_storage.py
from unittest.mock import MagicMock, patch

from src.services.license_storage import (
    get_license_file_path,
    get_license_key,
    set_license_key,
)


def test_get_license_file_path():
    """Test that the license file path is correct."""
    path = get_license_file_path()
    assert path.name == ".license"
    assert "QR_Studio" in str(path)


@patch("src.services.license_storage.get_license_file_path")
def test_get_license_key_exists(mock_get_path):
    """Test retrieving an existing license key."""
    mock_path = MagicMock()
    mock_path.exists.return_value = True
    mock_path.read_text.return_value = "valid_key"
    mock_get_path.return_value = mock_path

    key = get_license_key()
    assert key == "valid_key"


@patch("src.services.license_storage.get_license_file_path")
def test_get_license_key_not_exists(mock_get_path):
    """Test retrieving a non-existent license key."""
    mock_path = MagicMock()
    mock_path.exists.return_value = False
    mock_get_path.return_value = mock_path

    key = get_license_key()
    assert key == ""


@patch("src.services.license_storage.get_license_file_path")
def test_get_license_key_error(mock_get_path):
    """Test handling errors during key retrieval."""
    mock_path = MagicMock()
    mock_path.exists.return_value = True
    mock_path.read_text.side_effect = Exception("Read error")
    mock_get_path.return_value = mock_path

    key = get_license_key()
    assert key == ""


@patch("src.services.license_storage.get_license_file_path")
def test_set_license_key_success(mock_get_path):
    """Test successfully saving a license key."""
    mock_path = MagicMock()
    mock_get_path.return_value = mock_path

    result = set_license_key("new_key")

    assert result is True
    mock_path.parent.mkdir.assert_called_once_with(parents=True, exist_ok=True)
    mock_path.write_text.assert_called_once_with("new_key", encoding="utf-8")


@patch("src.services.license_storage.get_license_file_path")
def test_set_license_key_error(mock_get_path):
    """Test handling errors during key saving."""
    mock_path = MagicMock()
    mock_path.write_text.side_effect = Exception("Write error")
    mock_get_path.return_value = mock_path

    result = set_license_key("new_key")

    assert result is False
