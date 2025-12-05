# .admin/admin_keygen.py
import hashlib
import sys

# Secret salt (keep this hidden!)
SECRET_SALT = "my_super_secret_salt"


def generate_license_key(payload: str) -> str:
    """
    Generate a license key consisting of payload + signature.
    """
    # Combine payload with salt
    data = payload + SECRET_SALT
    # Hash with SHA-256
    signature = hashlib.sha256(data.encode()).hexdigest()
    # Encode license as payload|signature
    license_key = f"{payload}|{signature}"
    return license_key


if __name__ == "__main__":
    if len(sys.argv) > 1:
        payload = sys.argv[1]
    else:
        print("Usage: python admin_keygen.py <email_or_payload>")
        sys.exit(1)

    key = generate_license_key(payload)
    print(f"Generated license key for '{payload}': {key}")
