# tests/unit/test_validators.py
import pytest

from src.utils.validators import (
    validate_email,
    validate_email_payload,
    validate_phone,
    validate_vcard_fields,
    validate_wifi,
)


def test_validate_email_valid():
    assert validate_email("user@example.com") == "user@example.com"
    assert (
        validate_email("test.user+tag@sub.domain.co.uk")
        == "test.user+tag@sub.domain.co.uk"
    )


def test_validate_email_invalid():
    with pytest.raises(ValueError):
        validate_email("plainaddress")
    with pytest.raises(ValueError):
        validate_email("@missingusername.com")
    with pytest.raises(ValueError):
        validate_email("user@.com.my")
    with pytest.raises(ValueError):
        validate_email("")


def test_validate_phone_valid():
    # Test with international format
    assert validate_phone("+4790000000") == "+4790000000"
    # Test with region
    assert validate_phone("90000000", "NO") == "+4790000000"
    assert validate_phone("202-555-0125", "US") == "+12025550125"


def test_validate_phone_invalid():
    with pytest.raises(ValueError):
        validate_phone("123")
    with pytest.raises(ValueError):
        validate_phone("invalid")
    with pytest.raises(ValueError):
        validate_phone("")


def test_validate_wifi_valid():
    assert validate_wifi("MyNetwork", "password123", "WPA") == {
        "ssid": "MyNetwork",
        "password": "password123",
        "encryption": "WPA",
    }
    assert validate_wifi("OpenNetwork", "", "nopass") == {
        "ssid": "OpenNetwork",
        "password": "",
        "encryption": "nopass",
    }


def test_validate_wifi_invalid():
    with pytest.raises(ValueError, match="SSID is required"):
        validate_wifi("", "pass", "WPA")

    with pytest.raises(ValueError, match="SSID must be 32 bytes or less"):
        validate_wifi("A" * 33, "pass", "WPA")

    with pytest.raises(ValueError, match="Password is required"):
        validate_wifi("MyNet", "", "WPA")


def test_validate_vcard_valid():
    assert validate_vcard_fields("John Doe", "john@example.com", "+4790000000") == {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+4790000000",
    }
    # Optional fields
    assert validate_vcard_fields("Jane Doe") == {"name": "Jane Doe"}


def test_validate_vcard_invalid():
    with pytest.raises(ValueError, match="Name is required"):
        validate_vcard_fields("")

    with pytest.raises(ValueError):
        validate_vcard_fields("John", email="invalid-email")

    with pytest.raises(ValueError):
        validate_vcard_fields("John", phone="not-a-number")


def test_validate_wifi_password_length():
    with pytest.raises(ValueError, match="Password must be at least 8 characters"):
        validate_wifi("MyNet", "short", "WPA")


def test_validate_email_payload_valid():
    data = validate_email_payload("user@example.com", "Subject", "Body content")
    assert data == {
        "email": "user@example.com",
        "subject": "Subject",
        "body": "Body content",
    }


def test_validate_email_payload_invalid():
    # Subject too short
    with pytest.raises(ValueError, match="Subject must be at least 3 characters"):
        validate_email_payload("user@example.com", "Hi", "Body")

    # Payload too long
    long_body = "A" * 1000
    with pytest.raises(ValueError, match="Content too large"):
        validate_email_payload("user@example.com", "Subject", long_body)
