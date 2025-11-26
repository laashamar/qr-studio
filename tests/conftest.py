# tests/conftest.py

"""
Global Pytest configuration and fixtures.
Ensures the source directory is discoverable and manages the QApplication instance.
"""

import sys
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

# --- Path Setup ---
# Add the project root to sys.path so 'src' is importable
PROJECT_ROOT = Path(__file__).parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# --- Fixtures ---


@pytest.fixture(scope="session")
def qapp_cls():
    """
    Override pytest-qt's qapp fixture scope if necessary,
    or provide specific arguments to QApplication.
    """
    return QApplication


@pytest.fixture(autouse=True)
def setup_env(monkeypatch):
    """
    Sets up a consistent environment for all tests.
    """
    # Ensure we don't accidentally write to real user directories during tests
    monkeypatch.setenv("QR_STUDIO_TEST_MODE", "1")
