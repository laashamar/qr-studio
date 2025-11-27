# tests/conftest.py

"""
Global Pytest configuration and fixtures.
Ensures the source directory is discoverable and manages the QApplication instance.
"""

import os
import shutil
import sys
from pathlib import Path

# Force Qt to use the offscreen platform plugin to avoid display dependency issues
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Force software rendering for headless environments without GPU
os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")

import pytest

# --- Path Setup ---
# Add the project root to sys.path so 'src' is importable
# This must happen before importing src modules like reporting
PROJECT_ROOT = Path(__file__).parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# --- Fixtures ---


@pytest.fixture(scope="session")
def qapp_cls():
    """
    Lazily import QApplication so PySide6 is only imported when tests actually need it.
    This prevents import-time failures on runners missing system libs.
    """
    from PySide6.QtWidgets import QApplication

    return QApplication


@pytest.fixture(scope="session")
def qapp(qapp_cls):
    """
    Create or reuse the global QApplication instance.
    This fixture creates QApplication lazily to avoid premature Qt initialization.
    """
    app = qapp_cls.instance() or qapp_cls([])
    yield app


@pytest.fixture(autouse=True)
def setup_env(monkeypatch):
    """
    Sets up a consistent environment for all tests.
    """
    # Ensure we don't accidentally write to real user directories during tests
    monkeypatch.setenv("QR_STUDIO_TEST_MODE", "1")


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """
    Triggered after the terminal summary is displayed.
    Ensures reports are generated before moving them.
    """
    from src.reporting import generate_report_bundle

    # Assuming pytest-html generates 'report.html' in root
    # and pytest-cov generates 'htmlcov/' in root
    root_dir = Path.cwd()
    report_file = root_dir / "report.html"
    cov_dir = root_dir / "htmlcov"

    # Only generate bundle if both exist
    if report_file.exists() and cov_dir.exists():
        generate_report_bundle(report_file, cov_dir)

        # Cleanup source directories if they still exist (move might have done it)
        # But if shutil.move was used across filesystems, it copies then deletes.
        # We ensure they are gone from the root to keep the repo clean.
        if report_file.exists():
            try:
                report_file.unlink()
            except OSError:
                pass

        if cov_dir.exists():
            try:
                shutil.rmtree(cov_dir)
            except OSError:
                pass
