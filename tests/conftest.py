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

import contextlib
import gc
import tracemalloc

import pytest
from PySide6.QtCore import QCoreApplication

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


@contextlib.contextmanager
def _events_and_gc():
    # Ensure Qt deletes are processed before GC
    QCoreApplication.processEvents()
    gc.collect()
    yield
    QCoreApplication.processEvents()
    gc.collect()


@pytest.fixture(scope="function")
def memory_tracker():
    """
    Per-test isolated memory tracker with checkpoint support.

    Usage:
      - tracker.diff() -> bytes since baseline
      - tracker.checkpoint() -> resets baseline to current snapshot
    """
    tracemalloc.start()
    with _events_and_gc():
        baseline = tracemalloc.take_snapshot()

    class Tracker:
        _baseline = baseline

        def diff(self) -> int:
            with _events_and_gc():
                current = tracemalloc.take_snapshot()
            stats = current.compare_to(self._baseline, "lineno")
            return sum(s.size_diff for s in stats)

        def checkpoint(self) -> None:
            with _events_and_gc():
                self._baseline = tracemalloc.take_snapshot()

    tracker = Tracker()
    yield tracker
    # Ensure full reset per test
    tracemalloc.stop()
    with _events_and_gc():
        pass


@pytest.fixture(autouse=True, scope="session")
def mock_app_dirs(tmp_path_factory):
    """
    Configure test paths for hybrid persistence:
    1. LOG_DIR -> Temporary (Ensures clean log for every run, 0 errors).
    2. USER_DATA_DIR -> Real (Ensures HTML report exists after test finishes).
    """
    # Create a fresh temp directory for this test session's logs
    temp_log_dir = tmp_path_factory.mktemp("qr_studio_test_logs")

    # Patch the config object directly
    from src import config

    # OVERRIDE ONLY LOG_DIR
    # We leave config.USER_DATA_DIR alone so reports are saved to your real
    # AppData folder and won't be deleted before the browser opens them.
    config.LOG_DIR = temp_log_dir

    yield

    # No restore needed for LOG_DIR because the process is about to exit,
    # and we need the reporting hook (which runs after this) to still see
    # the temp_log_dir to find the correct (clean) log file.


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
