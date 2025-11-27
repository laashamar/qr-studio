# src/utils/validators.py
import re

import phonenumbers
from phonenumbers import NumberParseException


def validate_email(email: str) -> str:
    """
    Validate an email address using a regex pattern.
    Returns the normalized email string if valid, otherwise raises ValueError.
    """
    if not email:
        raise ValueError("Email address cannot be empty.")

    # Simple but effective regex for email validation
    pattern = r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)"
    if not re.match(pattern, email):
        raise ValueError(f"Invalid email address: {email}")

    return email.strip()


def validate_phone(number: str, region: str = None) -> str:
    """
    Validate a phone number using the phonenumbers library.
    Returns the number in E.164 format if valid, otherwise raises ValueError.
    """
    if not number:
        raise ValueError("Phone number cannot be empty.")

    try:
        parsed_number = phonenumbers.parse(number, region)
        if not phonenumbers.is_valid_number(parsed_number):
            raise ValueError(f"Invalid phone number: {number}")
        return phonenumbers.format_number(
            parsed_number, phonenumbers.PhoneNumberFormat.E164
        )
    except NumberParseException as e:
        raise ValueError(f"Could not parse phone number: {e}")


def validate_wifi(ssid: str, password: str, encryption: str) -> dict:
    """
    Validate Wi-Fi credentials.
    Returns a dictionary with validated fields if valid, otherwise raises ValueError.
    """
    if not ssid:
        raise ValueError("SSID cannot be empty.")

    if len(ssid.encode("utf-8")) > 32:
        raise ValueError("SSID must be 32 bytes or less.")

    if encryption in ["WPA", "WEP"] and not password:
        raise ValueError(f"Password is required for {encryption} encryption.")

    return {"ssid": ssid, "password": password, "encryption": encryption}


def validate_vcard_fields(name: str, email: str = None, phone: str = None) -> dict:
    """
    Validate vCard fields.
    Returns a dictionary with validated fields if valid, otherwise raises ValueError.
    """
    if not name:
        raise ValueError("Name is required for vCard.")

    validated_data = {"name": name}

    if email:
        validated_data["email"] = validate_email(email)

    if phone:
        # We don't enforce a region for vCard phone numbers as they might be
        # international but we still try to validate if it looks like a phone number
        try:
            validated_data["phone"] = validate_phone(phone)
        except ValueError:
            # Fallback: if strict validation fails, just accept it if it's not empty
            # This is a design choice: stricter validation is better,
            # but vCards can be messy.
            # Let's stick to strict validation as per requirements.
            raise ValueError(f"Invalid phone number in vCard: {phone}")

    return validated_data
