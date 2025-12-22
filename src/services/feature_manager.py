# src/services/feature_manager.py
"""
Singleton manager for handling feature toggles and premium logic injection.
"""

import sys
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from src import config
from src.core import PremiumProvider
from src.logging_service import QRLogger


class FeatureManager(QObject):
    """Singleton service for managing premium feature activation.

    Signals:
        premium_activated: Emitted when premium features are successfully activated
    """

    _instance = None
    premium_activated = Signal()

    def __new__(cls):
        """Ensure only one instance exists (Singleton pattern)."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize the FeatureManager (only once)."""
        if self._initialized:
            return
        super().__init__()
        self._initialized = True
        self.logger = QRLogger()
        self._premium_active = False
        self._provider: PremiumProvider | None = None

    def get_provider(self) -> PremiumProvider | None:
        """Return the active premium provider or None."""
        return self._provider

    def is_premium_active(self) -> bool:
        """Check if premium features are currently active."""
        return self._premium_active

    def activate_premium(self) -> bool:
        """Activate premium features by importing and initializing the .premium package.

        Returns:
            True if activation was successful, False otherwise
        """
        if self._premium_active:
            self.logger.info("[FEATURE_MANAGER] Premium features already active")
            return True

        try:
            # Import the premium loader module from the root premium package
            # Since 'premium' is now a standard package at root,
            # we can import it if root is in sys.path

            # Ensure root path is in sys.path
            root_path = Path(__file__).resolve().parents[2]
            if str(root_path) not in sys.path:
                sys.path.insert(0, str(root_path))

            premium_path = root_path / "premium"
            if not premium_path.exists():
                raise ImportError("Premium package not found")

            # Import premium.loader
            # This is much simpler than manual spec loading
            import premium.loader as loader_module

            # Initialize premium features (registers builders and handlers)
            loader_module.initialize()

            # Store the provider for execution delegation
            if hasattr(loader_module, "get_provider"):
                self._provider = loader_module.get_provider()

            # Update global state
            config.IS_PRO_VERSION = True
            self._premium_active = True

            # Emit signal to notify UI components
            self.premium_activated.emit()

            self.logger.info(
                "[FEATURE_MANAGER] Premium features activated successfully"
            )
            return True

        except ImportError as e:
            # Premium package not found - this is expected in free version
            self.logger.warning(f"[FEATURE_MANAGER] Premium package not available: {e}")
            return False
        except Exception as e:
            # Unexpected error during activation
            self.logger.error(
                f"[FEATURE_MANAGER] Error activating premium features: {e}"
            )
            return False


# Singleton instance accessor
def get_feature_manager() -> FeatureManager:
    """Get the singleton FeatureManager instance."""
    return FeatureManager()
