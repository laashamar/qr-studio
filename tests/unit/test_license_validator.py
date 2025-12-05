# tests/unit/test_license_validator.py
import hashlib

from src.services.license_validator import SECRET_SALT, validate_license


def test_validate_license_valid():
    """Test that a correctly generated key is validated successfully."""
    payload = "test@example.com"
    data = payload + SECRET_SALT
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
    data = payload + SECRET_SALT
    signature = hashlib.sha256(data.encode()).hexdigest()

    # Use the signature with a different payload
    wrong_key = f"other@example.com|{signature}"

    assert validate_license(wrong_key) is False
