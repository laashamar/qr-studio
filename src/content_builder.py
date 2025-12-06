# src/content_builder.py
"""
Content builders for non-text QR types.

Each builder is stateless and responsible for producing a content string
that QR generation workers can consume.

Design goals:
- Single responsibility per builder (Email, Phone, SMS)
- No coupling to UI or dialogs; builders accept plain dicts
- Use segno.helpers where appropriate; maintain email fallback behavior
- Expose registry CONTENT_BUILDERS keyed by config.QR_TYPE_*
- Support dynamic registration for premium features (WiFi, vCard)
"""

from __future__ import annotations

from typing import Dict, Protocol

from segno import helpers

from src import config


class Builder(Protocol):
    def build(self, data: Dict[str, str]) -> str:  # pragma: no cover - Protocol
        ...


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


# Free features registry (Email, Phone, SMS)
# Premium features (WiFi, vCard) are registered dynamically when activated
CONTENT_BUILDERS = {
    config.QR_TYPE_EMAIL: EmailContentBuilder(),
    config.QR_TYPE_PHONE: PhoneContentBuilder(),
    config.QR_TYPE_SMS: SMSContentBuilder(),
}


def register_builder(key: str, builder: Builder):
    """
    Register a content builder dynamically.
    
    This allows premium features to register their builders at runtime
    when activated via a valid license.
    
    Args:
        key: Builder key (e.g., config.QR_TYPE_WIFI)
        builder: Builder instance implementing the Builder protocol
    """
    CONTENT_BUILDERS[key] = builder


def get_builder(key: str) -> Builder | None:
    """
    Get a registered content builder.
    
    Args:
        key: Builder key (e.g., config.QR_TYPE_WIFI)
    
    Returns:
        Builder instance or None if not registered
    """
    return CONTENT_BUILDERS.get(key)


def has_builder(key: str) -> bool:
    """
    Check if a content builder is registered.
    
    Args:
        key: Builder key (e.g., config.QR_TYPE_WIFI)
    
    Returns:
        True if builder is registered, False otherwise
    """
    return key in CONTENT_BUILDERS


__all__ = ["CONTENT_BUILDERS", "register_builder", "get_builder", "has_builder"]
