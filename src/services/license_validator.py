# src/services/license_validator.py
"""
Service for validating license keys via the Lemon Squeezy API.
"""

import json
import urllib.error
import urllib.request


def validate_license(key: str) -> bool:
    """Validate license key using Lemon Squeezy API.
    Returns True if license is 'active'.
    """
    if not key:
        return False

    url = "https://api.lemonsqueezy.com/v1/licenses/validate"
    headers = {"Accept": "application/json", "Content-Type": "application/json"}

    try:
        data = {"license_key": key}
        json_data = json.dumps(data).encode("utf-8")

        req = urllib.request.Request(
            url, data=json_data, headers=headers, method="POST"
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status != 200:
                return False

            body = response.read()
            resp_json = json.loads(body)

            # Lemon Squeezy returns:
            # { "valid": true, "license_key": { "status": "active" ... } }
            if resp_json.get("valid") is True:
                return True

            return False

    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError):
        # Network error or invalid response -> Fail secure
        return False
    except Exception:
        return False
