# tests/unit/test_license_validator.py
import hashlib

import pytest  # Add pytest for monkeypatch if needed, though patch works too

import src.services.license_validator as lv
from src.services.license_validator import validate_license

# Fixed salt for testing
TEST_SALT = "test_salt_123"


@pytest.fixture(autouse=True)
def mock_salt(monkeypatch):
    """Ensure a consistent salt is used for all tests in this module."""
    monkeypatch.setattr(lv, "SECRET_SALT", TEST_SALT)


def test_validate_license_valid():
    """Test that a correctly generated key is validated successfully."""
    payload = "test@example.com"
    data = payload + TEST_SALT
    signature = hashlib.sha256(data.encode()).hexdigest()
    valid_key = f"{payload}|{signature}"

    assert validate_license(valid_key) is True


def test_validate_license_invalid_signature():
    """Test that a key with an incorrect signature is rejected."""
    payload = "test@example.com"
    invalid_key = f"{payload}|invalid_signature"

    assert validate_license(invalid_key) is False


def test_validate_license_malformed_key():
    """Test that a key without the separator is rejected."""
    malformed_key = "just_some_text"
    assert validate_license(malformed_key) is False


def test_validate_license_empty_key():
    """Test that an empty key is rejected."""
    assert validate_license("") is False


def test_validate_license_wrong_payload():
    """Test that a valid signature for a different payload is rejected."""
    payload = "test@example.com"
    data = payload + TEST_SALT
    signature = hashlib.sha256(data.encode()).hexdigest()

    # Use the signature with a different payload
    wrong_key = f"other@example.com|{signature}"

    assert validate_license(wrong_key) is False


def test_validate_license_missing_salt(monkeypatch):
    """Test behavior when salt is not set (None)."""
    monkeypatch.setattr(lv, "SECRET_SALT", None)
    # Depending on implementation, this might raise or return False.
    # If the code attempts payload + None, it raises TypeError.
    # We should probably handle that in the source code if we want it to be robust,
    # or assert it raises TypeError.
    # Current implementation in license_validator.py does `payload + SECRET_SALT`.
    with pytest.raises(TypeError):
        validate_license("test|sig")
