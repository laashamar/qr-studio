# src/services/feature_manager.py
"""
Feature Manager Service - Singleton

Manages premium feature activation through license validation.
When a valid license is detected, it imports and initializes the .premium
package, enabling premium features without requiring a restart.
"""

from PySide6.QtCore import QObject, Signal

from src import config
from src.core import PremiumProvider
from src.logging_service import QRLogger


class FeatureManager(QObject):
    """
    Singleton service for managing premium feature activation.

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
        """
        Activate premium features by importing and initializing the .premium package.

        Returns:
            True if activation was successful, False otherwise
        """
        if self._premium_active:
            self.logger.info("[FEATURE_MANAGER] Premium features already active")
            return True

        try:
            # Import the premium loader module from the root .premium package
            # This works because PyInstaller bundles it, even if not in public repo
            import importlib.util
            import sys
            from pathlib import Path

            # Locate the .premium package at the root level
            # Use resolve() and parents[2] for clearer path navigation
            root_path = Path(__file__).resolve().parents[2]
            premium_path = root_path / ".premium"

            if not premium_path.exists():
                raise ImportError(".premium package not found")

            # Add premium package to sys.path temporarily
            path_was_added = False
            if str(root_path) not in sys.path:
                sys.path.insert(0, str(root_path))
                path_was_added = True

            try:
                # Now we can import .premium as a package
                # Import __init__ first to make it a package
                premium_init_path = premium_path / "__init__.py"
                spec_init = importlib.util.spec_from_file_location(
                    ".premium", premium_init_path
                )
                if spec_init and spec_init.loader:
                    premium_pkg = importlib.util.module_from_spec(spec_init)
                    sys.modules[".premium"] = premium_pkg
                    spec_init.loader.exec_module(premium_pkg)

                # Now import the loader module
                loader_path = premium_path / "loader.py"
                spec = importlib.util.spec_from_file_location(
                    ".premium.loader", loader_path
                )
                if spec and spec.loader:
                    loader_module = importlib.util.module_from_spec(spec)
                    sys.modules[".premium.loader"] = loader_module
                    spec.loader.exec_module(loader_module)

                    # Initialize premium features (registers builders and handlers)
                    loader_module.initialize()

                    # Store the provider for execution delegation
                    if hasattr(loader_module, "get_provider"):
                        self._provider = loader_module.get_provider()

                else:
                    raise ImportError("Failed to load .premium.loader module")
            finally:
                # Clean up sys.path if we added to it
                if path_was_added and str(root_path) in sys.path:
                    sys.path.remove(str(root_path))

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
