# src/services/license_validator.py
import hashlib
import os

# Secret salt (must match admin_keygen.py)
SECRET_SALT = os.environ.get("QR_STUDIO_SECRET_SALT")


def validate_license(key: str) -> bool:
    """
    Validate license key by checking payload + signature.
    Pure function: depends only on input and constant salt.
    """
    if not key:
        return False

    try:
        payload, signature = key.split("|")
    except ValueError:
        return False

    data = payload + SECRET_SALT
    expected_signature = hashlib.sha256(data.encode()).hexdigest()

    return signature == expected_signature
