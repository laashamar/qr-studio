# .premium/loader.py
"""
Loader for premium features.
Responsible for initializing and registering premium builders and logic
into the main application context at runtime.
"""

from src import config
from src.content_builder import register_builder

from .premium_builders import VCardContentBuilder, WiFiContentBuilder
from .provider import PremiumProviderImpl

_provider_instance = None


def initialize():
    """
    Initialize premium features.
    Registers premium content builders and sets global premium state.
    """
    global _provider_instance

    # Register WiFi Builder
    register_builder(config.QR_TYPE_WIFI, WiFiContentBuilder())

    # Register vCard Builder
    register_builder(config.QR_TYPE_VCARD, VCardContentBuilder())

    # Initialize Provider
    _provider_instance = PremiumProviderImpl()


def get_provider():
    """Return the instantiated premium provider."""
    return _provider_instance
