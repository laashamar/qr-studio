# tests/unit/test_license_validator.py
import json
from unittest.mock import MagicMock, patch

from src.services.license_validator import validate_license


def test_validate_license_valid():
    """Test API call returns valid."""
    mock_response = MagicMock()
    mock_response.status = 200
    mock_response.read.return_value = json.dumps({"valid": True}).encode("utf-8")
    mock_response.__enter__.return_value = mock_response

    with patch("urllib.request.urlopen", return_value=mock_response) as mock_urlopen:
        assert validate_license("any-key") is True
        mock_urlopen.assert_called_once()


def test_validate_license_invalid_api_response():
    """Test API call returns invalid status."""
    mock_response = MagicMock()
    mock_response.status = 200
    mock_response.read.return_value = json.dumps({"valid": False}).encode("utf-8")
    mock_response.__enter__.return_value = mock_response

    with patch("urllib.request.urlopen", return_value=mock_response):
        assert validate_license("any-key") is False


def test_validate_license_http_error():
    """Test HTTP error (e.g. 404/500) returns False."""
    mock_response = MagicMock()
    mock_response.status = 500
    mock_response.__enter__.return_value = mock_response

    with patch("urllib.request.urlopen", return_value=mock_response):
        assert validate_license("any-key") is False


def test_validate_license_network_exception():
    """Test network exception returns False."""
    with patch("urllib.request.urlopen", side_effect=TimeoutError):
        assert validate_license("any-key") is False


def test_validate_license_empty_key():
    assert validate_license("") is False
