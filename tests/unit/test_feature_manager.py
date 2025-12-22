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


@patch("src.services.feature_manager.Path.exists")
def test_activate_premium_with_existing_package(mock_exists):
    """Verify activation succeeds when .premium package exists."""
    # Reset the feature manager state
    fm = FeatureManager()
    fm._premium_active = False
    config.IS_PRO_VERSION = False

    # Simulate .premium package exists
    mock_exists.return_value = True

    # Clear any cached modules
    modules_to_clear = [k for k in sys.modules.keys() if k.startswith(".premium")]
    for mod in modules_to_clear:
        del sys.modules[mod]

    # Mock importlib to avoid actual import errors
    with patch("importlib.util.spec_from_file_location") as mock_spec:
        mock_module = Mock()
        mock_loader = Mock()
        mock_spec.return_value.loader = mock_loader
        mock_module.initialize = Mock()

        with patch("importlib.util.module_from_spec", return_value=mock_module):
            result = fm.activate_premium()

    # Activation should succeed with mocks
    assert result is True
    assert fm.is_premium_active() is True
    assert config.IS_PRO_VERSION is True

    # Clean up
    fm._premium_active = False
    config.IS_PRO_VERSION = False


@patch("src.services.feature_manager.Path.exists")
def test_activate_premium_signal_emitted(mock_exists, qtbot):
    """Verify premium_activated signal is emitted on successful activation."""
    fm = FeatureManager()
    fm._premium_active = False
    config.IS_PRO_VERSION = False

    # Simulate .premium package exists
    mock_exists.return_value = True

    # Clear any cached modules
    modules_to_clear = [k for k in sys.modules.keys() if k.startswith(".premium")]
    for mod in modules_to_clear:
        del sys.modules[mod]

    # Mock importlib
    with patch("importlib.util.spec_from_file_location") as mock_spec:
        mock_module = Mock()
        mock_loader = Mock()
        mock_spec.return_value.loader = mock_loader
        mock_module.initialize = Mock()

        with patch("importlib.util.module_from_spec", return_value=mock_module):
            with qtbot.waitSignal(fm.premium_activated, timeout=1000):
                result = fm.activate_premium()

    assert result is True
    assert fm.is_premium_active() is True
    assert config.IS_PRO_VERSION is True

    # Clean up
    fm._premium_active = False
    config.IS_PRO_VERSION = False
