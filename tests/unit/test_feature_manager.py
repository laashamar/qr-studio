# tests/unit/test_feature_manager.py
"""Unit tests for the FeatureManager service."""

import sys
from unittest.mock import Mock, patch

import pytest

from src import config
from src.services.feature_manager import FeatureManager, get_feature_manager


@pytest.fixture(autouse=True)
def reset_feature_manager_singleton():
    """Reset the FeatureManager singleton before and after each test."""
    # Setup
    FeatureManager._instance = None
    yield
    # Teardown
    FeatureManager._instance = None


def test_feature_manager_singleton():
    """Verify FeatureManager follows singleton pattern."""
    fm1 = FeatureManager()
    fm2 = FeatureManager()
    assert fm1 is fm2


def test_get_feature_manager():
    """Verify get_feature_manager returns singleton instance."""
    fm1 = get_feature_manager()
    fm2 = get_feature_manager()
    assert fm1 is fm2
    assert isinstance(fm1, FeatureManager)


def test_is_premium_active_default_false():
    """Verify premium is not active by default."""
    fm = FeatureManager()
    assert fm.is_premium_active() is False


def test_activate_premium_success_with_sys_modules(qtbot):
    """Verify activation succeeds when premium.loader is mocked in sys.modules."""
    # Ensure clean state
    if "premium" in sys.modules:
        del sys.modules["premium"]
    if "premium.loader" in sys.modules:
        del sys.modules["premium.loader"]

    fm = FeatureManager()
    fm._premium_active = False
    config.IS_PRO_VERSION = False

    # Create mocks
    # We let MagicMock handle the structure automatically to avoid identity confusion
    mock_loader = Mock()
    mock_premium = Mock()

    # CRITICAL: For 'import premium.loader' to work and return mock_loader,
    # the parent package mock must have the submodule as an attribute.
    mock_premium.loader = mock_loader

    # Configure expectations if needed (optional)
    mock_loader.get_provider.return_value = "mock_provider"

    # Patch sys.modules
    # We explicitly map 'premium.loader' and 'premium'
    with patch.dict(
        sys.modules, {"premium": mock_premium, "premium.loader": mock_loader}
    ):
        with qtbot.waitSignal(fm.premium_activated, timeout=1000):
            result = fm.activate_premium()

    assert result is True
    assert fm.is_premium_active() is True
    assert config.IS_PRO_VERSION is True

    # verify 'initialize()' was called on the mock loader
    mock_loader.initialize.assert_called_once()

    assert fm.get_provider() == "mock_provider"

    # Cleanup
    fm._premium_active = False
    config.IS_PRO_VERSION = False


def test_activate_premium_failure_import_error():
    """Verify graceful failure when premium package is missing."""
    fm = FeatureManager()
    fm._premium_active = False
    config.IS_PRO_VERSION = False

    # Ensure premium.loader is NOT in sys.modules
    # And allow import to fail naturally (or force side_effect if it exists)

    # We need to ensure that the import raises ImportError.
    # We can use patch.dict to clean sys.modules, but the actual import statement
    # will search the filesystem. Since 'premium' directory is gone (renamed
    # to .premium), the import should fail naturally in this environment!
    # But just to be sure (in case there's leftover pyc or something),
    # let's ensure it fails.

    # Actually, relying on the environment is good integration testing,
    # but for unit testing we might want to force it.

    # If we want to mock the failure, we might need patch('builtins.__import__')
    # which is hard.
    # Alternatively, just run it expecting false because we renamed the folder.

    # Let's rely on the real file system state first: we renamed 'premium'
    # to '.premium', so 'import premium.loader' SHOULD fail.

    with patch.dict(sys.modules):
        # Clear if present
        if "premium.loader" in sys.modules:
            del sys.modules["premium.loader"]

        result = fm.activate_premium()

    assert result is False
    assert fm.is_premium_active() is False
    assert config.IS_PRO_VERSION is False
