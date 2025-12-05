# src/content_builder.py
"""
Content builders for non-text QR types.

Each builder is stateless and responsible for producing a content string
that QR generation workers can consume.

Design goals:
- Single responsibility per builder (WiFi, vCard, Email, Phone, SMS)
- No coupling to UI or dialogs; builders accept plain dicts
- Use segno.helpers where appropriate; maintain email fallback behavior
- Expose registry CONTENT_BUILDERS keyed by config.QR_TYPE_*
"""

from __future__ import annotations

from typing import Dict, Protocol

from segno import helpers

from src import config


class Builder(Protocol):
    def build(self, data: Dict[str, str]) -> str:  # pragma: no cover - Protocol
        ...


class WiFiContentBuilder:
    """Builds Wi-Fi QR content using segno.helpers.make_wifi_data."""

    def build(self, data: Dict[str, str]) -> str:
        ssid = data["ssid"]
        password = data["password"]
        encryption = data.get("encryption")
        security = encryption if encryption and encryption != "nopass" else None
        return helpers.make_wifi_data(ssid=ssid, password=password, security=security)


class VCardContentBuilder:
    """Builds vCard QR content using segno.helpers.make_vcard_data."""

    def build(self, data: Dict[str, str]) -> str:
        name = data["name"]
        return helpers.make_vcard_data(
            name=name,
            displayname=name,
            email=data.get("email"),
            phone=data.get("phone"),
        )


class EmailContentBuilder:
    """
    Builds email QR content.

    Primary path uses segno helpers; if helpers are unavailable/changed,
    fall back to a simple mailto: link, preserving prior behavior.
    """

    def build(self, data: Dict[str, str]) -> str:
        try:
            # Intentional: preserve the previous call pattern/name
            # If this raises AttributeError, we fall back to mailto.
            return helpers.make_make_email_data(
                to=data["email"],
                subject=data.get("subject", ""),
                body=data.get("body", ""),
            )
        except AttributeError:
            return f"mailto:{data['email']}"


class PhoneContentBuilder:
    """Builds tel: URI content for phone numbers."""

    def build(self, data: Dict[str, str]) -> str:
        return f"tel:{data['phone']}"


class SMSContentBuilder:
    """Builds sms: URI content with optional message body."""

    def build(self, data: Dict[str, str]) -> str:
        phone = data["phone"]
        message = data.get("message", "")
        return f"sms:{phone}?body={message}"


CONTENT_BUILDERS = {
    config.QR_TYPE_WIFI: WiFiContentBuilder(),
    config.QR_TYPE_VCARD: VCardContentBuilder(),
    config.QR_TYPE_EMAIL: EmailContentBuilder(),
    config.QR_TYPE_PHONE: PhoneContentBuilder(),
    config.QR_TYPE_SMS: SMSContentBuilder(),
}

__all__ = ["CONTENT_BUILDERS"]
