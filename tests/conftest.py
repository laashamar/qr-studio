# tests/conftest.py

"""
Pytest configuration and hooks.
Implements the "Temp-to-AppData" workflow:
1. Generate reports in system TEMP (to avoid file locks/incomplete writes).
2. On session finish, move artifacts to %LOCALAPPDATA%/QR-Studio.
3. Inject Strict Palette CSS and cross-links.
4. Clean up TEMP completely.
5. Rotate old logs (keep last 10).
"""

import os
import shutil
import sys
import tempfile
import webbrowser
from datetime import datetime
from pathlib import Path

import pytest

# Ensure src is discoverable even if pyproject.toml misbehaves
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from src import config  # noqa: E402

# --- Paths Setup ---

# 1. System Temp Directory (Workspace during test run)
TEMP_DIR = Path(tempfile.gettempdir())
TEMP_REPORT = TEMP_DIR / "report.html"
TEMP_COVERAGE_DIR = TEMP_DIR / "htmlcov"
TEMP_COVERAGE_FILE = TEMP_DIR / ".coverage"

# 2. Permanent Storage (AppData)
try:
    BASE_DIR = Path(os.environ["LOCALAPPDATA"])
except KeyError:
    BASE_DIR = Path.home() / ".local" / "share"  # Linux/Mac fallback

APP_DATA_DIR = BASE_DIR / "QR-Studio"


# --- Strict CSS Palette ---
STRICT_CSS = f"""
<style>
    body {{
        background-color: {config.PALETTE_BACKGROUND} !important;
        color: {config.PALETTE_TEXT} !important;
        font-family: 'Segoe UI', sans-serif;
    }}

    /* Global Containers */
    .results-table, #results-table, .summary, .panel, .col-summary, .mb-3 {{
        background-color: {config.PALETTE_CONTAINER} !important;
        color: {config.PALETTE_TEXT} !important;
        border: 1px solid {config.PALETTE_ACCENT} !important;
    }}

    /* Table Headers & Rows */
    th {{
        background-color: {config.PALETTE_BACKGROUND} !important;
        color: {config.PALETTE_TEXT} !important;
        border-bottom: 2px solid {config.PALETTE_ACCENT} !important;
    }}
    td {{
        border-bottom: 1px solid {config.PALETTE_CONTAINER} !important;
        color: {config.PALETTE_TEXT} !important;
    }}

    /* Typography & Links */
    h1, h2, h3, h4, p, span, div {{
        color: {config.PALETTE_TEXT} !important;
    }}
    a, .col-links {{
        color: {config.PALETTE_ACCENT} !important;
        text-decoration: none;
        font-weight: bold;
    }}
    a:hover {{
        text-decoration: underline;
    }}

    /* Status Colors - Strict Adherence */

    /* Passed: Neutral Container */
    .passed, .passed .col-result {{
        background-color: {config.PALETTE_CONTAINER} !important;
        color: {config.PALETTE_ACCENT} !important;
    }}

    /* Failed/Error: Accent Background (High Vis) */
    .failed, .error, .failed .col-result, .error .col-result {{
        background-color: {config.PALETTE_ACCENT} !important;
        color: {config.PALETTE_BACKGROUND} !important;
        font-weight: bold;
    }}

    /* Skipped: Background color with accent border */
    .skipped, .skipped .col-result {{
        background-color: {config.PALETTE_BACKGROUND} !important;
        color: {config.PALETTE_ACCENT} !important;
        border: 1px dashed {config.PALETTE_ACCENT} !important;
    }}

    /* Logs */
    .log, pre, .log code {{
        background-color: {config.PALETTE_BACKGROUND} !important;
        color: {config.PALETTE_TEXT} !important;
        border: 1px solid {config.PALETTE_ACCENT} !important;
    }}

    /* Coverage Button */
    .cov-btn {{
        display: inline-block;
        margin-top: 10px;
        background-color: {config.PALETTE_ACCENT};
        color: {config.PALETTE_BACKGROUND} !important;
        padding: 8px 16px;
        border-radius: 4px;
        font-weight: bold;
        text-align: center;
    }}
    .cov-btn:hover {{
        background-color: {config.PALETTE_TEXT};
        color: {config.PALETTE_BACKGROUND} !important;
        text-decoration: none;
    }}
</style>
"""


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """
    Dynamically configure pytest to output to System Temp directory.
    This overrides any paths in pyproject.toml.
    """
    # 1. Force HTML Report to Temp
    config.option.htmlpath = str(TEMP_REPORT)
    config.option.self_contained_html = True

    # 2. Force Coverage to Temp
    # Note: We manipulate the plugin's config directly if possible, or via cov args
    # This ensures .coverage and htmlcov/ land in TEMP_DIR
    config.option.cov_report = {"html": str(TEMP_COVERAGE_DIR)}

    # Ensure cwd doesn't get polluted by .coverage
    os.environ["COVERAGE_FILE"] = str(TEMP_COVERAGE_FILE)


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    """
    Executed AFTER the test session is completely torn down.
    This is the safe place to move files because pytest-html has finished writing.
    """
    # Only run on main worker
    if hasattr(config, "workerinput"):
        return

    # Generate Timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    # Destination Paths
    final_report_name = f"report_{timestamp}.html"
    final_cov_name = f"coverage_{timestamp}"

    dest_report = APP_DATA_DIR / final_report_name
    dest_cov_dir = APP_DATA_DIR / final_cov_name

    # Ensure AppData dir exists
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # --- 1. Process & Move HTML Report ---
    if TEMP_REPORT.exists():
        try:
            # Inject CSS and Links BEFORE moving
            with open(TEMP_REPORT, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            if "</head>" in content:
                content = content.replace("</head>", f"{STRICT_CSS}</head>")

            link_html = (
                f'<div style="margin: 20px 0; text-align: right;">'
                f'<a href="./{final_cov_name}/index.html" '
                f'class="cov-btn" target="_blank">'
                f"View Coverage Report</a></div>"
            )

            if "<body>" in content:
                content = content.replace("<body>", f"<body>{link_html}")
            else:
                content = link_html + content

            # Write directly to Destination
            with open(dest_report, "w", encoding="utf-8") as f:
                f.write(content)

            print(f"\n[QR-Studio] Report saved: {dest_report}")

        except Exception as e:
            print(f"\n[Error] Processing report: {e}")

    # --- 2. Move Coverage Directory ---
    if TEMP_COVERAGE_DIR.exists():
        try:
            if dest_cov_dir.exists():
                shutil.rmtree(dest_cov_dir)
            shutil.move(str(TEMP_COVERAGE_DIR), str(dest_cov_dir))
            print(f"[QR-Studio] Coverage saved: {dest_cov_dir}")
        except Exception as e:
            print(f"\n[Error] Moving coverage: {e}")

    # --- 3. Strict Cleanup of Temp ---
    # We remove the original files from Temp so it stays clean
    cleanup_targets = [TEMP_REPORT, TEMP_COVERAGE_DIR, TEMP_COVERAGE_FILE]
    for target in cleanup_targets:
        if target.exists():
            try:
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    os.remove(target)
            except Exception:
                pass  # Swallow temp cleanup errors

    # --- 4. Rotation (Keep last 10 sets) ---
    _rotate_artifacts()

    # --- 5. Auto-Open ---
    if dest_report.exists():
        try:
            webbrowser.open(dest_report.as_uri())
        except Exception:
            pass


def _rotate_artifacts():
    """
    Maintains only the 10 most recent report/coverage pairs.
    """
    try:
        # Get all html reports
        reports = sorted(APP_DATA_DIR.glob("report_*.html"), key=os.path.getmtime)

        if len(reports) > 10:
            to_delete = reports[:-10]
            for report in to_delete:
                # 1. Delete the HTML report
                try:
                    os.remove(report)
                    print(f"[Cleanup] Removed old report: {report.name}")
                except Exception:
                    pass

                # 2. Delete the corresponding coverage folder
                # Expecting name format: report_YYYY...html -> coverage_YYYY...
                timestamp_part = report.stem.replace("report_", "")
                cov_dir = APP_DATA_DIR / f"coverage_{timestamp_part}"

                if cov_dir.exists():
                    try:
                        shutil.rmtree(cov_dir)
                        print(f"[Cleanup] Removed old coverage: {cov_dir.name}")
                    except Exception:
                        pass
    except Exception as e:
        print(f"[Warning] Rotation failed: {e}")
