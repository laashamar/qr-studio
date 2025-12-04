# tests/unit/test_reporting.py

import shutil
from unittest.mock import patch

import pytest

from src import config
from src.reporting import (
    _inject_navigation,
    _prune_old_reports,
    generate_report_bundle,
)


# Anchor: reporting-mock-platformdirs
@pytest.fixture
def mock_platformdirs(tmp_path):
    with patch("src.reporting.config.USER_DATA_DIR", new=tmp_path / "app_data") as mock:
        yield mock


# Anchor: reporting-mock-webbrowser
@pytest.fixture
def mock_webbrowser():
    with patch("src.reporting.webbrowser.open") as mock:
        yield mock


# Anchor: reporting-generate-bundle-success
def test_generate_report_bundle(tmp_path, mock_platformdirs, mock_webbrowser):
    # Setup source files
    report_path = tmp_path / "report.html"
    report_path.write_text("<html><body></body></html>", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()
    (cov_dir / "index.html").write_text("coverage", encoding="utf-8")

    app_data = config.USER_DATA_DIR
    app_data.mkdir(parents=True, exist_ok=True)

    with patch("src.reporting.config.LOG_DIR", new=app_data):
        # Create a clean log file (no errors)
        (app_data / config.LOG_FILENAME).write_text(
            "INFO: dummy log content", encoding="utf-8"
        )

        # Run
        generate_report_bundle(report_path, cov_dir)

    # Verify
    app_data = config.USER_DATA_DIR
    reports_dir = app_data / "reports"
    assert reports_dir.exists()

    subdirs = list(reports_dir.iterdir())
    assert len(subdirs) == 1
    timestamp_dir = subdirs[0]

    assert (timestamp_dir / "report.html").exists()
    assert (timestamp_dir / "htmlcov").exists()
    assert (timestamp_dir / config.LOG_FILENAME).exists()

    # Check browser opened
    mock_webbrowser.assert_called_once()


# Anchor: reporting-inject-clean
def test_inject_navigation_clean_log(tmp_path):
    """Test injection with a clean log (State A - Thumbs Up)."""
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

    # Create dummy clean log
    log_file = tmp_path / config.LOG_FILENAME
    log_file.write_text("INFO: System started\nINFO: All good", encoding="utf-8")

    # Use a real file path for the test context
    with patch("src.reporting.styles.REPORT_CSS", ".qr-button {}"):
        _inject_navigation(html_file, "coverage_folder")

    content = html_file.read_text(encoding="utf-8")

    # Assertions for State A
    assert "View Coverage" in content
    assert "coverage_folder/index.html" in content
    assert "Camera Log: Clean" in content
    assert "log-btn-clean" in content
    assert "👍" in content  # Thumbs up icon
    assert f'href="./{config.LOG_FILENAME}"' in content


# Anchor: reporting-inject-error
def test_inject_navigation_error_log(tmp_path):
    """Test injection with a dirty log (State B - Warning)."""
    html_file = tmp_path / "test_report.html"
    html_file.write_text("<html><body></body></html>", encoding="utf-8")

    # Create dummy error log
    log_file = tmp_path / config.LOG_FILENAME
    log_file.write_text(
        "INFO: Start\nERROR: Camera failed\nCRITICAL: Crash", encoding="utf-8"
    )

    with patch("src.reporting.styles.REPORT_CSS", ".qr-button {}"):
        _inject_navigation(html_file, "coverage_folder")

    content = html_file.read_text(encoding="utf-8")

    # Assertions for State B
    assert "Camera Log: 2 Errors" in content
    assert "log-btn-error" in content
    assert "⚠️" in content  # Warning icon


# Anchor: reporting-inject-missing
def test_inject_navigation_missing_log(tmp_path):
    """Test injection when log file is missing."""
    html_file = tmp_path / "test_report.html"
    html_file.write_text("<html><body></body></html>", encoding="utf-8")

    # Ensure log file does NOT exist at html_file.parent / config.LOG_FILENAME
    # tmp_path should be empty except for html_file

    _inject_navigation(html_file, "coverage_folder")

    content = html_file.read_text(encoding="utf-8")

    assert "Log Missing" in content
    assert "log-btn-error" in content


# Anchor: reporting-prune-old
def test_prune_old_reports(tmp_path):
    """
    Test pruning logic with logger mocked to prevent polluting the test report.
    """
    # Create more than MAX_REPORT_HISTORY folders
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    for i in range(15):
        # Create dummy folders: 2025-01-01 to 2025-01-15
        (reports_dir / f"2025-01-{i + 1:02d}_00-00-00").mkdir()

    # PATCH: Prevent logging to the real file during this test
    with patch("src.reporting.logger") as mock_logger:
        _prune_old_reports(reports_dir)

        # Optional: Verify the logger was told to log the pruning
        # We expect 5 deletions (15 total - 10 kept = 5 pruned)
        assert mock_logger.info.call_count == 5

    remaining = list(reports_dir.iterdir())
    assert len(remaining) == config.MAX_REPORT_HISTORY
    remaining_names = sorted([p.name for p in remaining])
    # Ensure the oldest kept file is the 6th one (01-01 to 01-05 were deleted)
    assert remaining_names[0] == "2025-01-06_00-00-00"


# Anchor: reporting-generate-bundle-browser-error
def test_generate_report_bundle_browser_error(
    tmp_path, mock_platformdirs, mock_webbrowser
):
    report_path = tmp_path / "report.html"
    report_path.write_text("content", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()
    (cov_dir / "index.html").write_text("coverage", encoding="utf-8")

    # Mock log file presence to avoid warnings unrelated to browser
    app_data = config.USER_DATA_DIR
    app_data.mkdir(parents=True, exist_ok=True)
    with patch("src.reporting.config.LOG_DIR", new=app_data):
        (app_data / config.LOG_FILENAME).write_text("log", encoding="utf-8")

        mock_webbrowser.side_effect = Exception("No browser found")

        with patch("src.reporting.logger") as mock_logger:
            generate_report_bundle(report_path, cov_dir)

            found = any(
                "Failed to open web browser" in str(call)
                for call in mock_logger.warning.call_args_list
            )
            assert found


def test_generate_report_bundle_missing_sources(tmp_path):
    """Test early return if source files don't exist."""
    # Paths that don't exist
    report_path = tmp_path / "missing.html"
    cov_dir = tmp_path / "missing_dir"

    with patch("src.reporting.logger") as mock_logger:
        generate_report_bundle(report_path, cov_dir)

        # Should log warning and return
        mock_logger.warning.assert_called_once()
        assert "not found" in str(mock_logger.warning.call_args)


def test_generate_report_bundle_permissions_error(tmp_path, mock_platformdirs):
    """Test error handling during directory creation or file move."""
    report_path = tmp_path / "report.html"
    report_path.write_text("content", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()

    # Mock destination directory creation to fail
    with patch("pathlib.Path.mkdir", side_effect=OSError("Permission Denied")):
        with patch("src.reporting.logger") as mock_logger:
            generate_report_bundle(report_path, cov_dir)

            mock_logger.error.assert_called()
            assert "Failed to create destination" in str(mock_logger.error.call_args)


def test_prune_old_reports_locked_file(tmp_path):
    """Test that _prune_old_reports handles PermissionError gracefully."""
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    # Create old folders
    for i in range(15):
        (reports_dir / f"2025-01-{i + 1:02d}_00-00-00").mkdir()

    # Mock shutil.rmtree to raise PermissionError for one specific folder
    original_rmtree = shutil.rmtree

    def side_effect(path):
        if "2025-01-01" in str(path):
            raise PermissionError("File locked")
        original_rmtree(path)

    with patch("shutil.rmtree", side_effect=side_effect):
        with patch("src.reporting.logger") as mock_logger:
            _prune_old_reports(reports_dir)

            # Should have logged a warning for the locked file
            found_warning = any(
                "Could not delete" in str(call)
                for call in mock_logger.warning.call_args_list
            )
            assert found_warning
