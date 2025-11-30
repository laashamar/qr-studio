# src/reporting.py

"""
Handles the aggregation, processing, and persistence of test reports.
Ensures thread-safe file operations and maintains a history of recent reports.
"""

import shutil
import webbrowser
from datetime import datetime
from pathlib import Path

import platformdirs
from bs4 import BeautifulSoup

from src import config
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
    app_data_dir = Path(platformdirs.user_data_dir(config.APP_NAME))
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
            log_dir = Path(platformdirs.user_data_dir(config.APP_NAME))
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

    # 4. Pruning (Cleanup)
    _prune_old_reports(app_data_dir / "reports")

    # 5. Launch
    try:
        webbrowser.open(final_report_path.as_uri())
    except Exception as e:
        logger.warning(f"Failed to open web browser: {e}")


def _inject_navigation(html_path: Path, coverage_folder_name: str) -> None:
    """
    Injects CSS and a navigation button into the HTML report.
    Uses atomic write pattern to prevent file corruption.
    """
    with open(html_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    # Inject CSS
    if soup.head:
        style_tag = soup.new_tag("style")
        style_tag.string = config.BUTTON_CSS
        soup.head.append(style_tag)

    # Inject Button
    button_tag = soup.new_tag(
        "a",
        href=f"./{coverage_folder_name}/index.html",
        attrs={"class": "qr-button"},
    )
    button_tag.string = "View Coverage"

    # Inject Camera Log Button
    log_button = soup.new_tag(
        "a",
        href=f"./{config.LOG_FILENAME}",
        attrs={"class": "qr-button"},
        style="margin-left: 10px;",
    )
    log_button.string = "Camera.log"

    # Insert at top of body or specific summary div if available
    summary_div = soup.find("div", class_="summary")
    if summary_div:
        summary_div.insert(0, log_button)
        summary_div.insert(0, button_tag)
    elif soup.body:
        soup.body.insert(0, log_button)
        soup.body.insert(0, button_tag)

    # Atomic Write
    temp_file = html_path.with_suffix(".html.tmp")
    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(str(soup))

    temp_file.replace(html_path)
    logger.info("Successfully injected navigation into report.")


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
