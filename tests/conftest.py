# tests/conftest.py

"""
Pytest configuration and hooks.
Handles post-test operations:
- Creates timestamped container folders in AppData.
- Moves artifacts (report, coverage) into the container.
- Injects "Nordic Dark" CSS and navigation links.
- Enforces a clean project root.
- Rotates old TestRun folders.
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
SOURCE_REPORT = Path("report.html")
SOURCE_COVERAGE = Path("htmlcov")
SOURCE_COVERAGE_FILE = Path(".coverage")

# Nordic Dark Palette
# Background: #222831 (Deep Grey)
# Containers: #393E46 (Lighter Grey)
# Accents: #948979 (Muted Earth/Bronze)
# Text: #DFD0B8 (Beige)

NORDIC_DARK_STYLE = """
<style>
    body {
        background-color: #222831 !important;
        color: #DFD0B8 !important;
        font-family: 'Segoe UI', sans-serif;
    }
    .results-table, .summary, .panel {
        background-color: #393E46 !important;
        color: #DFD0B8 !important;
        border: 1px solid #948979 !important;
        box-shadow: none !important;
    }
    th {
        background-color: #222831 !important;
        color: #DFD0B8 !important;
        border-bottom: 2px solid #948979 !important;
    }
    td {
        border-bottom: 1px solid #555 !important;
        color: #DFD0B8 !important;
    }
    a {
        color: #948979 !important;
        text-decoration: none;
        font-weight: bold;
    }
    a:hover {
        color: #DFD0B8 !important;
        text-decoration: underline;
    }
    h1, h2, h3 {
        color: #DFD0B8 !important;
    }

    /* Status Colors (Subtle/Muted) */
    .passed { background-color: #2E4033 !important; color: #A5D6A7 !important; }
    .failed { background-color: #4A2C2C !important; color: #EF9A9A !important; }
    .error { background-color: #4A2C2C !important; color: #EF9A9A !important; }
    .skipped { background-color: #4A3B2C !important; color: #FFE082 !important; }

    /* Navigation Button */
    .nav-btn {
        position: fixed;
        top: 20px;
        right: 20px;
        background-color: #948979;
        color: #222831 !important;
        padding: 10px 20px;
        text-decoration: none;
        border-radius: 4px;
        font-weight: bold;
        box-shadow: 0 2px 5px rgba(0,0,0,0.5);
        z-index: 1000;
        transition: background-color 0.2s;
    }
    .nav-btn:hover {
        background-color: #DFD0B8;
        color: #222831 !important;
        text-decoration: none;
    }
</style>
"""


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    """
    Hook called after whole test run finishes.
    We use trylast=True to ensure the HTML report is generated before we try to move it.
    """
    # We only want to run this on the main worker (if running parallel)
    if hasattr(session.config, "workerinput"):
        return

    # 1. Safety Check: Ensure report exists and has content
    if not SOURCE_REPORT.exists() or SOURCE_REPORT.stat().st_size == 0:
        print("\n[Post-Process] Report missing or empty. Aborting move.")
        return

    _process_artifacts()


def _process_artifacts():
    """
    Moves artifacts to AppData container, styles them, and cleans root.
    """
    # 2. Ensure storage directory exists
    if not APP_DATA_DIR.exists():
        try:
            APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            print(f"\n[Post-Process] Error creating directory: {e}")
            return

    # 3. Create Timestamped Container
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    container_name = f"TestRun_{timestamp}"
    container_path = APP_DATA_DIR / container_name

    try:
        container_path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        print(f"\n[Post-Process] Error creating container: {e}")
        return

    # Define target paths inside the container
    target_report = container_path / "report.html"
    target_coverage_dir = container_path / "coverage"

    # 4. Inject CSS and Link into HTML Report
    try:
        with open(SOURCE_REPORT, "r", encoding="utf-8") as f:
            content = f.read()

        # Inject Style in Head
        if "</head>" in content:
            content = content.replace("</head>", f"{NORDIC_DARK_STYLE}</head>")
        else:
            content = NORDIC_DARK_STYLE + content

        # Inject Button in Body
        link_html = '<a href="./coverage/index.html" class="nav-btn">View Coverage</a>'

        if "</body>" in content:
            content = content.replace("</body>", f"{link_html}</body>")
        else:
            content += link_html

        with open(SOURCE_REPORT, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        print(f"\n[Post-Process] Warning: Could not inject styles: {e}")

    # 5. Move Artifacts to Container
    try:
        # Move HTML Report
        shutil.move(str(SOURCE_REPORT), target_report)
        print(f"\n[Post-Process] Report moved to: {target_report}")

        # Move Coverage Directory (renaming htmlcov -> coverage)
        if SOURCE_COVERAGE.exists():
            shutil.move(str(SOURCE_COVERAGE), target_coverage_dir)
            print(f"[Post-Process] Coverage moved to: {target_coverage_dir}")

    except Exception as e:
        print(f"\n[Post-Process] Error moving artifacts: {e}")

    # 6. Strict Cleanup of Root
    if SOURCE_COVERAGE_FILE.exists():
        try:
            os.remove(SOURCE_COVERAGE_FILE)
            print("[Post-Process] Cleaned up .coverage file")
        except Exception:
            pass

    # Double check sources are gone
    if SOURCE_REPORT.exists():
        try:
            os.remove(SOURCE_REPORT)
        except Exception:
            pass
    if SOURCE_COVERAGE.exists():
        try:
            shutil.rmtree(SOURCE_COVERAGE)
        except Exception:
            pass

    # 7. Rotate Old Containers (Keep last 10)
    _rotate_containers()

    # 8. Open Report
    try:
        print("[Post-Process] Opening report in browser...")
        webbrowser.open(target_report.as_uri())
    except Exception as e:
        print(f"\n[Post-Process] Failed to open browser: {e}")


def _rotate_containers():
    """
    Keeps only the 10 most recent TestRun containers.
    """
    try:
        # Glob all TestRun folders
        containers = sorted(APP_DATA_DIR.glob("TestRun_*"), key=os.path.getmtime)

        if len(containers) > 10:
            to_delete = containers[:-10]
            for folder in to_delete:
                try:
                    shutil.rmtree(folder)
                    print(f"[Post-Process] Deleted old run: {folder.name}")
                except Exception:
                    pass
    except Exception as e:
        print(f"\n[Post-Process] Error during rotation: {e}")
