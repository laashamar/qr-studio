# src/services/license_validator.py
import hashlib

# Secret salt (must match admin_keygen.py)
SECRET_SALT = "my_super_secret_salt"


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
