import shutil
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
    with patch("src.reporting.config.USER_DATA_DIR", new=tmp_path / "app_data") as mock:
        # We need to ensure the mock behaves like a Path if it's accessed directly,
        # but here we are replacing the constant with a concrete Path object (tmp_path).
        # However, patch(..., new=...) replaces the object.
        # config.USER_DATA_DIR is a Path object.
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

    # Setup dummy log file
    # Since we patched USER_DATA_DIR with a Path, we can use it directly
    app_data = config.USER_DATA_DIR
    app_data.mkdir(parents=True, exist_ok=True)

    # We also need to patch LOG_DIR because generate_report_bundle uses it
    # to find the log file. In config.py, LOG_DIR = USER_DATA_DIR, but we
    # should patch it to be sure or ensure consistency.
    # For this test, let's assume we need to patch config.LOG_DIR as well if it's used.
    # But wait, the fixture only patched USER_DATA_DIR.
    # Let's update the fixture to patch both or ensure they point to the same temp path.

    # Actually, let's just patch LOG_DIR in the fixture or here.
    # But first, let's fix the test code to use the patched value.
    # In the fixture I used `new=tmp_path / "app_data"`.
    # So `src.reporting.config.USER_DATA_DIR` IS `tmp_path / "app_data"`.

    # We also need to ensure config.LOG_DIR points to the same place for the
    # test to work as the code copies from LOG_DIR.
    with patch("src.reporting.config.LOG_DIR", new=app_data):
        (app_data / config.LOG_FILENAME).write_text(
            "dummy log content", encoding="utf-8"
        )

        # Run
        generate_report_bundle(report_path, cov_dir)

    # Verify
    app_data = config.USER_DATA_DIR
    reports_dir = app_data / "reports"
    assert reports_dir.exists()

    # Check that a timestamped folder was created
    subdirs = list(reports_dir.iterdir())
    assert len(subdirs) == 1
    timestamp_dir = subdirs[0]

    # Check files moved
    assert (timestamp_dir / "report.html").exists()
    assert (timestamp_dir / "htmlcov").exists()
    assert (timestamp_dir / config.LOG_FILENAME).exists()
    assert (timestamp_dir / config.LOG_FILENAME).read_text(
        encoding="utf-8"
    ) == "dummy log content"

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
    app_data = config.USER_DATA_DIR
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
    assert "Camera.log" in content
    assert f'href="./{config.LOG_FILENAME}"' in content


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


def test_generate_report_bundle_mkdir_error(
    tmp_path, mock_platformdirs, mock_webbrowser
):
    """Test handling of OSError when creating destination directory."""
    report_path = tmp_path / "report.html"
    report_path.write_text("content", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()

    # Mock Path.mkdir to raise OSError
    with patch("src.reporting.logger") as mock_logger:
        with patch("src.reporting.Path.mkdir", side_effect=OSError("Disk full")):
            generate_report_bundle(report_path, cov_dir)

        mock_logger.error.assert_called()
        assert (
            "Failed to create destination directory"
            in mock_logger.error.call_args[0][0]
        )

    mock_webbrowser.assert_not_called()


def test_generate_report_bundle_move_error(
    tmp_path, mock_platformdirs, mock_webbrowser
):
    """Test handling of shutil.Error when moving files."""
    report_path = tmp_path / "report.html"
    report_path.write_text("content", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()

    # Mock shutil.move to raise shutil.Error
    with patch("src.reporting.logger") as mock_logger:
        with patch(
            "src.reporting.shutil.move", side_effect=shutil.Error("Move failed")
        ):
            generate_report_bundle(report_path, cov_dir)

        mock_logger.error.assert_called()
        assert "Failed to move report files" in mock_logger.error.call_args[0][0]

    mock_webbrowser.assert_not_called()


def test_generate_report_bundle_browser_error(
    tmp_path, mock_platformdirs, mock_webbrowser
):
    """Test handling of exception when opening browser."""
    report_path = tmp_path / "report.html"
    report_path.write_text("content", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()
    (cov_dir / "index.html").write_text("coverage", encoding="utf-8")

    mock_webbrowser.side_effect = Exception("No browser found")

    with patch("src.reporting.logger") as mock_logger:
        generate_report_bundle(report_path, cov_dir)

        mock_logger.warning.assert_called()
        # Check if any warning call contains the message
        found = any(
            "Failed to open web browser" in str(call)
            for call in mock_logger.warning.call_args_list
        )
        assert found, "Expected warning about browser failure not found"


def test_prune_old_reports_permission_error(tmp_path):
    """Test handling of PermissionError during pruning."""
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    # Create enough folders to trigger pruning
    for i in range(config.MAX_REPORT_HISTORY + 5):
        (reports_dir / f"2025-01-{i + 1:02d}_00-00-00").mkdir()

    def side_effect(path):
        if "01-01" in str(path):  # Fail on the first one
            raise PermissionError("Locked")
        return None

    with patch("src.reporting.logger") as mock_logger:
        with patch("src.reporting.shutil.rmtree", side_effect=side_effect):
            _prune_old_reports(reports_dir)

        mock_logger.warning.assert_called()
        found = any(
            "Could not delete" in str(call)
            for call in mock_logger.warning.call_args_list
        )
        assert found, "Expected warning about deletion failure not found"


def test_inject_navigation_error(tmp_path):
    """Test handling of exception during navigation injection."""
    with patch(
        "src.reporting._inject_navigation", side_effect=Exception("Inject failed")
    ):
        with patch("src.reporting.config.USER_DATA_DIR", new=tmp_path):
            # Create dummy source files
            report_path = tmp_path / "report.html"
            report_path.write_text("content", encoding="utf-8")
            cov_dir = tmp_path / "htmlcov"
            cov_dir.mkdir()

            with patch("src.reporting.logger") as mock_logger:
                generate_report_bundle(report_path, cov_dir)

                mock_logger.error.assert_called()
                assert (
                    "Failed to inject HTML navigation"
                    in mock_logger.error.call_args[0][0]
                )


def test_generate_report_bundle_missing_log_file(
    tmp_path, mock_platformdirs, mock_webbrowser
):
    """Test that bundle generation succeeds even if log file is missing."""
    report_path = tmp_path / "report.html"
    report_path.write_text("content", encoding="utf-8")
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()
    (cov_dir / "index.html").write_text("coverage", encoding="utf-8")

    # Ensure log file does NOT exist in app data
    app_data = config.USER_DATA_DIR
    app_data.mkdir(parents=True, exist_ok=True)
    log_file = app_data / config.LOG_FILENAME
    if log_file.exists():
        log_file.unlink()

    with patch("src.reporting.logger") as mock_logger:
        # Patch LOG_DIR to match USER_DATA_DIR for this test
        with patch("src.reporting.config.LOG_DIR", new=app_data):
            generate_report_bundle(report_path, cov_dir)

        # Should warn about missing log file
        mock_logger.warning.assert_any_call("Log file not found, skipping copy.")

    # Verify report still moved
    reports_dir = app_data / "reports"
    subdirs = list(reports_dir.iterdir())
    assert len(subdirs) == 1
    timestamp_dir = subdirs[0]
    assert (timestamp_dir / "report.html").exists()
    assert not (timestamp_dir / config.LOG_FILENAME).exists()
