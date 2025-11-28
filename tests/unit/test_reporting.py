# tests/unit/test_reporting.py
from pathlib import Path
from unittest.mock import patch

import pytest

from src import config
from src.reporting import (
    _inject_navigation,
    _prune_old_reports,
    generate_report_bundle,
)


@pytest.fixture
def mock_platformdirs(tmp_path):
    with patch("src.reporting.platformdirs.user_data_dir") as mock:
        # Use a temp dir as the user data dir
        mock.return_value = str(tmp_path / "app_data")
        yield mock


@pytest.fixture
def mock_webbrowser():
    with patch("src.reporting.webbrowser.open") as mock:
        yield mock


def test_generate_report_bundle(tmp_path, mock_platformdirs, mock_webbrowser):
    # Setup source files
    report_path = tmp_path / "report.html"
    report_path.write_text("<html><body></body></html>", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()
    (cov_dir / "index.html").write_text("coverage", encoding="utf-8")

    # Run
    generate_report_bundle(report_path, cov_dir)

    # Verify
    app_data = Path(mock_platformdirs.return_value)
    reports_dir = app_data / "reports"
    assert reports_dir.exists()

    # Check that a timestamped folder was created
    subdirs = list(reports_dir.iterdir())
    assert len(subdirs) == 1
    timestamp_dir = subdirs[0]

    # Check files moved
    assert (timestamp_dir / "report.html").exists()
    assert (timestamp_dir / "htmlcov").exists()

    # Check browser opened
    mock_webbrowser.assert_called_once()


def test_generate_report_bundle_missing_source(
    tmp_path, mock_platformdirs, mock_webbrowser
):
    # Missing files
    report_path = tmp_path / "missing.html"
    cov_dir = tmp_path / "missing_dir"

    generate_report_bundle(report_path, cov_dir)

    # Should not create app data or open browser
    app_data = Path(mock_platformdirs.return_value)
    assert not app_data.exists()
    mock_webbrowser.assert_not_called()


def test_inject_navigation(tmp_path):
    html_file = tmp_path / "test_report.html"
    html_content = """
    <html>
        <head></head>
        <body>
            <div class="summary"></div>
        </body>
    </html>
    """
    html_file.write_text(html_content, encoding="utf-8")

    _inject_navigation(html_file, "coverage_folder")

    content = html_file.read_text(encoding="utf-8")
    assert "View Coverage" in content
    assert "coverage_folder/index.html" in content
    assert config.BUTTON_CSS in content


def test_prune_old_reports(tmp_path):
    # Create more than MAX_REPORT_HISTORY folders
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    # Create 15 folders (assuming MAX is 10)
    # Names must be sortable to simulate timestamps
    for i in range(15):
        (reports_dir / f"2025-01-{i + 1:02d}_00-00-00").mkdir()

    _prune_old_reports(reports_dir)

    remaining = list(reports_dir.iterdir())
    assert len(remaining) == config.MAX_REPORT_HISTORY

    # Verify the oldest ones were deleted (names are sorted)
    # The ones remaining should be the "largest" strings (latest dates)
    # i=0 is 01, i=14 is 15.
    # We expect 06 to 15 to remain (10 items).
    remaining_names = sorted([p.name for p in remaining])
    assert remaining_names[0] == "2025-01-06_00-00-00"
