# src/reporting.py

"""
Handles the aggregation, processing, and persistence of test reports.
Ensures thread-safe file operations and maintains a history of recent reports.
"""

import shutil
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Tuple

from bs4 import BeautifulSoup

from src import config, styles
from src.logging_service import QRLogger

# Configure logging for CI visibility
logger = QRLogger()


def generate_report_bundle(temp_report_path: Path, temp_cov_dir: Path) -> None:
    """
    Moves temporary report files to a persistent user data location, injects
    navigation logic, and prunes old reports.

    Args:
        temp_report_path: Path to the generated HTML report file.
        temp_cov_dir: Path to the generated coverage directory.
    """
    if not temp_report_path.exists() or not temp_cov_dir.exists():
        logger.warning("Report sources not found. Skipping bundle generation.")
        return

    # 1. Destination Setup
    app_data_dir = config.USER_DATA_DIR
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    dest_dir = app_data_dir / "reports" / timestamp

    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        logger.error(f"Failed to create destination directory {dest_dir}: {e}")
        return

    # 2. Atomic Move
    # Define destination paths
    final_report_path = dest_dir / temp_report_path.name
    final_cov_dir = dest_dir / temp_cov_dir.name

    try:
        shutil.move(str(temp_report_path), str(final_report_path))
        shutil.move(str(temp_cov_dir), str(final_cov_dir))

        # Copy log file to report bundle
        try:
            log_dir = config.LOG_DIR
            log_file = log_dir / config.LOG_FILENAME
            if log_file.exists():
                shutil.copy(log_file, dest_dir / config.LOG_FILENAME)
                logger.info(f"Copied log file to {dest_dir}")
            else:
                logger.warning("Log file not found, skipping copy.")
        except Exception as e:
            logger.warning(f"Failed to copy log file: {e}")

        logger.info(f"Moved reports to {dest_dir}")
    except (OSError, shutil.Error) as e:
        logger.error(f"Failed to move report files: {e}")
        return

    # 3. HTML Injection (Atomic Write)
    try:
        _inject_navigation(final_report_path, final_cov_dir.name)
    except Exception as e:
        logger.error(f"Failed to inject HTML navigation: {e}")

    # 3b. Inject CSS into Coverage Report (Recursive)
    try:
        _inject_css_into_coverage(final_cov_dir)
    except Exception as e:
        logger.error(f"Failed to inject CSS into coverage report: {e}")

    # 4. Pruning (Cleanup)
    _prune_old_reports(app_data_dir / "reports")

    # 5. Launch
    try:
        webbrowser.open(final_report_path.as_uri())
    except Exception as e:
        logger.warning(f"Failed to open web browser: {e}")


def _analyze_log_health(log_path: Path) -> Tuple[int, bool]:
    """
    Parses the log file to determine system health.
    Returns: (error_count, is_file_missing)
    """
    error_count = 0
    if not log_path.exists():
        return 0, True

    try:
        with open(log_path, "r", encoding="utf-8") as f:
            for line in f:
                if "ERROR" in line or "CRITICAL" in line:
                    error_count += 1
    except Exception as e:
        logger.error(f"Failed to parse log file for health check: {e}")
        return 0, True

    return error_count, False


def _inject_navigation(html_path: Path, coverage_folder_name: str) -> None:
    """
    Injects CSS and 'Smart Status' navigation buttons into the HTML report.
    Uses atomic write pattern to prevent file corruption.
    """
    with open(html_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    # 1. Inject CSS
    if soup.head:
        style_tag = soup.new_tag("style")
        style_tag.string = styles.REPORT_CSS
        soup.head.append(style_tag)

    # 2. Analyze Log Health for Smart Button
    log_path = html_path.parent / config.LOG_FILENAME
    error_count, is_missing = _analyze_log_health(log_path)

    # 3. Configure Smart Log Button (Design 2)
    log_btn_attrs = {"class": "qr-button"}
    log_btn_text = ""
    log_btn_icon = ""

    if is_missing:
        log_btn_attrs["class"] += " log-btn-error"
        log_btn_text = "Log Missing"
        log_btn_icon = "⚠️"
    elif error_count == 0:
        log_btn_attrs["class"] += " log-btn-clean"
        log_btn_text = "Camera Log: Clean"
        log_btn_icon = "👍"  # Thumbs up
    else:
        log_btn_attrs["class"] += " log-btn-error"
        log_btn_text = f"Camera Log: {error_count} Errors"
        log_btn_icon = "⚠️"  # Warning Triangle

    # Create the Log Button Element
    log_button = soup.new_tag(
        "a",
        href=f"./{config.LOG_FILENAME}",
        **log_btn_attrs,
    )
    # Combine text and animated icon span
    log_button.string = log_btn_text
    icon_span = soup.new_tag("span", attrs={"class": "icon"})
    icon_span.string = log_btn_icon
    log_button.append(icon_span)

    # 4. Create Coverage Button
    cov_button = soup.new_tag(
        "a",
        href=f"./{coverage_folder_name}/index.html",
        attrs={"class": "qr-button cov-btn"},
    )
    cov_button.string = "View Coverage"
    cov_icon = soup.new_tag("span", attrs={"class": "icon"})
    cov_icon.string = "📊"  # Chart icon
    cov_button.append(cov_icon)

    # 5. Insert Buttons (Order: Log | Coverage)
    # Insert at top of body or specific summary div if available
    summary_div = soup.find("div", class_="summary")
    target = summary_div if summary_div else soup.body

    if target:
        # Prepend in reverse order to appear left-to-right: [Log] [Coverage]
        target.insert(0, cov_button)
        target.insert(0, log_button)

    # Atomic Write
    temp_file = html_path.with_suffix(".html.tmp")
    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(str(soup))

    temp_file.replace(html_path)
    logger.info("Successfully injected Smart Status buttons into report.")


def _prune_old_reports(reports_dir: Path) -> None:
    """
    Keeps only the config.MAX_REPORT_HISTORY most recent report folders.
    Handles file locks gracefully on Windows.
    """
    try:
        # List directories matching timestamp pattern roughly
        # We assume all folders in 'reports' are reports.
        folders = [f for f in reports_dir.iterdir() if f.is_dir()]

        # Sort alphabetically (equivalent to chronological for ISO format)
        folders.sort(key=lambda f: f.name, reverse=True)

        if len(folders) > config.MAX_REPORT_HISTORY:
            for folder_to_remove in folders[config.MAX_REPORT_HISTORY :]:
                try:
                    shutil.rmtree(folder_to_remove)
                    logger.info(f"Pruned old report: {folder_to_remove.name}")
                except (PermissionError, OSError) as e:
                    logger.warning(
                        f"Could not delete {folder_to_remove.name} (locked?): {e}"
                    )

    except Exception as e:
        logger.error(f"Error during pruning: {e}")


def _inject_css_into_coverage(cov_dir: Path) -> None:
    """
    Recursively injects the global report CSS into all HTML files
    in the coverage directory.
    """
    if not cov_dir.exists():
        return

    for html_file in cov_dir.rglob("*.html"):
        try:
            with open(html_file, "r", encoding="utf-8") as f:
                soup = BeautifulSoup(f, "html.parser")

            if soup.head:
                style_tag = soup.new_tag("style")
                style_tag.string = styles.REPORT_CSS
                soup.head.append(style_tag)

                with open(html_file, "w", encoding="utf-8") as f:
                    f.write(str(soup))
        except Exception as e:
            logger.warning(f"Failed to inject CSS into {html_file.name}: {e}")
