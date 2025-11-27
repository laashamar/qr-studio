# tests/unit/test_reporting.py

"""
Unit tests for the reporting module.
Verifies file operations, HTML injection, and directory pruning.
"""

from unittest.mock import patch

from bs4 import BeautifulSoup

from src import config
from src.reporting import _inject_navigation, _prune_old_reports, generate_report_bundle


def test_pruning_logic(tmp_path):
    """
    Verify that _prune_old_reports keeps exactly the 10 newest folders.
    """
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    # Create 15 dummy folders with timestamp-like names
    # "2023-01-01", "2023-01-02", etc.
    for i in range(1, 16):
        folder_name = f"2023-01-{i:02d}_12-00-00"
        (reports_dir / folder_name).mkdir()

    _prune_old_reports(reports_dir)

    remaining = sorted([f.name for f in reports_dir.iterdir()])

    # Should keep 06 to 15 (10 items)
    assert len(remaining) == 10
    assert remaining[0] == "2023-01-06_12-00-00"
    assert remaining[-1] == "2023-01-15_12-00-00"


def test_atomic_injection_success(tmp_path):
    """
    Verify HTML injection adds the CSS and Button correctly using a temp file.
    """
    # Create dummy HTML
    html_content = "<html><head></head><body><div class='summary'></div></body></html>"
    report_file = tmp_path / "report.html"
    report_file.write_text(html_content, encoding="utf-8")

    _inject_navigation(report_file, "coverage_dir")

    # Read back
    soup = BeautifulSoup(report_file.read_text(encoding="utf-8"), "html.parser")

    # Check CSS
    style = soup.find("style")
    assert style is not None
    assert config.BUTTON_CSS in style.string

    # Check Button
    btn = soup.find("a", class_="qr-button")
    assert btn is not None
    assert btn.string == "View Coverage"
    assert btn["href"] == "./coverage_dir/index.html"


def test_pruning_resilience_locked_files(tmp_path, caplog):
    """
    Verify that pruning logs a warning and continues if a folder is locked.
    """
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    # Create 12 folders (so 2 need deletion)
    for i in range(1, 13):
        (reports_dir / f"folder_{i:02d}").mkdir()

    # Mock shutil.rmtree to raise PermissionError for the oldest folder
    with patch("shutil.rmtree", side_effect=[PermissionError("Locked"), None]):
        _prune_old_reports(reports_dir)

    # Check logs
    assert "Could not delete" in caplog.text
    assert "Locked" in caplog.text


def test_generate_report_bundle_integration(tmp_path):
    """
    Test the full flow of generate_report_bundle using mocks for external interactions.
    """
    # Setup source files
    src_report = tmp_path / "report.html"
    src_report.write_text("<html><body></body></html>")
    src_cov = tmp_path / "htmlcov"
    src_cov.mkdir()

    # Mock platformdirs and webbrowser
    with patch("src.reporting.platformdirs.user_data_dir") as mock_dir:
        with patch("src.reporting.webbrowser.open") as mock_browser:
            # Set dest to a subdir in tmp_path
            fake_user_data = tmp_path / "UserData"
            mock_dir.return_value = str(fake_user_data)

            generate_report_bundle(src_report, src_cov)

            # Verification
            reports_dir = fake_user_data / "reports"
            assert reports_dir.exists()

            # Should contain one timestamped folder
            folders = list(reports_dir.iterdir())
            assert len(folders) == 1
            timestamp_folder = folders[0]

            # Check files moved
            assert (timestamp_folder / "report.html").exists()
            assert (timestamp_folder / "htmlcov").exists()

            # Check browser opened
            assert mock_browser.called
