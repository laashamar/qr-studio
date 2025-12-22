# .premium/premium_builders.py
"""
Premium content builders for WiFi and vCard.
These builders are registered dynamically when premium features are activated.
"""

from typing import Dict

from segno import helpers


class WiFiContentBuilder:
    """Builds Wi-Fi network configuration strings."""

    def build(self, data: Dict[str, str]) -> str:
        # Map UI encryption defaults to Segno helpers if needed,
        # but helpers.make_wifi_data handles standard keys usually.
        # Looking at config.py:
        # WIFI_ENC_NONE = "nopass"
        # WIFI_ENC_WPA = "WPA"
        # WIFI_ENC_WPA3 = "WPA3"

        ssid = data.get("ssid", "")
        password = data.get("password")
        security = data.get("security")
        is_hidden = data.get("hidden", False)

        # Segno expects 'WPA' or 'WEP' or None.
        # 'nopass' should be treated as None for security in standard MECARD/WIFI
        # string usually, but let's check what make_wifi_data expects.
        # Assuming standard usage:
        if security == "nopass":
            security = None

        return helpers.make_wifi_data(
            ssid=ssid, password=password, security=security, hidden=is_hidden
        )


class VCardContentBuilder:
    """Builds vCard contact strings."""

    def build(self, data: Dict[str, str]) -> str:
        # Construct vCard 3.0 string
        # data might contain: name, email, phone, org, title, url, etc.
        # Using helpers.make_vcard_data

        return helpers.make_vcard_data(
            name=data.get("name", ""),
            displayname=data.get("displayname", data.get("name", "")),
            email=data.get("email"),
            phone=data.get("phone"),
            org=data.get("org"),
            title=data.get("title"),
            url=data.get("url"),
            street=data.get("street"),
            city=data.get("city"),
            region=data.get("region"),
            zipcode=data.get("zipcode"),
            country=data.get("country"),
        )
