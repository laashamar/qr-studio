# tests/unit/test_feature_manager.py
"""
Unit tests for the FeatureManager service.
"""

import sys
from unittest.mock import MagicMock, patch

import pytest

from src import config
from src.services.feature_manager import FeatureManager, get_feature_manager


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


def test_activate_premium_with_existing_package():
    """Verify activation succeeds when .premium package exists."""
    # Reset the feature manager state
    fm = FeatureManager()
    fm._premium_active = False
    config.IS_PRO_VERSION = False
    
    # Clear any cached modules
    modules_to_clear = [k for k in sys.modules.keys() if k.startswith(".premium")]
    for mod in modules_to_clear:
        del sys.modules[mod]
    
    result = fm.activate_premium()
    
    # Since .premium package exists in the repo, activation should succeed
    assert result is True
    assert fm.is_premium_active() is True
    assert config.IS_PRO_VERSION is True
    
    # Clean up
    fm._premium_active = False
    config.IS_PRO_VERSION = False


def test_activate_premium_already_active():
    """Verify activation returns True if already active."""
    fm = FeatureManager()
    fm._premium_active = True
    
    result = fm.activate_premium()
    
    assert result is True
    assert fm.is_premium_active() is True


def test_activate_premium_signal_emitted(qtbot):
    """Verify premium_activated signal is emitted on successful activation."""
    fm = FeatureManager()
    fm._premium_active = False
    config.IS_PRO_VERSION = False
    
    # Clear any cached modules
    modules_to_clear = [k for k in sys.modules.keys() if k.startswith(".premium")]
    for mod in modules_to_clear:
        del sys.modules[mod]
    
    with qtbot.waitSignal(fm.premium_activated, timeout=1000):
        result = fm.activate_premium()
    
    assert result is True
    assert fm.is_premium_active() is True
    assert config.IS_PRO_VERSION is True
    
    # Clean up
    fm._premium_active = False
    config.IS_PRO_VERSION = False
