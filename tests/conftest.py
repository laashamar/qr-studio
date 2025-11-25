# tests/conftest.py

"""
Pytest configuration and hooks.
Handles post-test operations like report rotation and automatic browser opening.
This eliminates the need for a separate runner script.
"""

import os
import shutil
import webbrowser
from datetime import datetime
from pathlib import Path

import pytest

# Constants
# Windows: C:\Users\Username\AppData\Local\QR-Studio
APP_DATA_DIR = Path(os.environ["LOCALAPPDATA"]) / "QR-Studio"
SOURCE_REPORT = "report.html"


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    """
    Hook called after whole test run finishes.
    We use trylast=True to ensure the HTML report is generated before we try to move it.
    """
    # We only want to run this on the main worker (if running parallel)
    if hasattr(session.config, "workerinput"):
        return

    # Ensure the source report exists before trying to process it
    if not Path(SOURCE_REPORT).exists():
        return

    _process_report()


def _process_report():
    """
    Moves the report to AppData, rotates old logs, and opens the browser.
    """
    # 1. Ensure storage directory exists
    if not APP_DATA_DIR.exists():
        try:
            APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            print(f"\n[Post-Process] Error creating directory: {e}")
            return

    # 2. Move and Rename Report
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    target_filename = f"test_report_{timestamp}.html"
    target_path = APP_DATA_DIR / target_filename

    try:
        shutil.copy(SOURCE_REPORT, target_path)
        print(f"\n[Post-Process] Report saved to: {target_path}")
    except Exception as e:
        print(f"\n[Post-Process] Error saving report: {e}")
        return

    # 3. Rotate Old Reports (Keep last 10)
    try:
        # Glob all reports and sort by modification time (oldest first)
        reports = sorted(APP_DATA_DIR.glob("test_report_*.html"), key=os.path.getmtime)

        if len(reports) > 10:
            reports_to_delete = reports[:-10]  # Take all except last 10
            for report in reports_to_delete:
                try:
                    os.remove(report)
                    print(f"[Post-Process] Deleted old report: {report.name}")
                except Exception:
                    pass
    except Exception as e:
        print(f"\n[Post-Process] Error during log rotation: {e}")

    # 4. Open Report
    try:
        print("[Post-Process] Opening report in browser...")
        webbrowser.open(target_path.as_uri())
    except Exception as e:
        print(f"\n[Post-Process] Failed to open browser: {e}")
