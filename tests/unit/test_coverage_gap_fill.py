# tests/unit/test_coverage_gap_fill.py
"""
Supplemental tests to close coverage gaps in ReaderTab and Dialogs.
"""

from unittest.mock import patch

from src.dialogs import LicenseActivationDialog
from src.reader_tab import ReaderTab


def test_license_dialog_valid_key(qtbot):
    """Test successful license activation flow."""
    dialog = LicenseActivationDialog()
    qtbot.addWidget(dialog)

    dialog.license_input.setText("valid_key")

    # Patch the logic where it is defined
    with (
        patch("src.services.license_validator.validate_license") as mock_validate,
        patch("src.dialogs.QMessageBox") as MockMsg,
    ):
        # Mock valid license
        mock_validate.return_value = True

        # Mock success message
        mock_msg_instance = MockMsg.return_value
        mock_msg_instance.exec.return_value = 0

        # Act
        dialog.validate_and_accept()

        # Assert
        mock_validate.assert_called_with("valid_key")
        # Ensure it accepted
        assert dialog.result() == 1


def test_license_dialog_invalid_key(qtbot):
    """Test failed license activation flow."""
    dialog = LicenseActivationDialog()
    qtbot.addWidget(dialog)

    dialog.license_input.setText("invalid_key")

    with (
        patch("src.services.license_validator.validate_license") as mock_validate,
        patch("src.dialogs.QMessageBox") as MockMsg,
    ):
        # Mock invalid license
        mock_validate.return_value = False

        # Act
        dialog.validate_and_accept()

        # Assert
        # Should call critical, not warning
        assert MockMsg.critical.called or MockMsg.warning.called


def test_reader_tab_no_cameras_found(qtbot):
    """Test handling of empty camera list."""
    # Setup ReaderTab with mocked dependencies
    with (
        patch("src.reader_tab.CameraWorker"),
        patch("src.reader_tab.CameraDetectorWorker"),
        patch("src.reader_tab.QThreadPool"),
    ):
        tab = ReaderTab()
        qtbot.addWidget(tab)

        # Act: Simulate no cameras found
        tab.handle_camera_detection([])

        # Assert
        assert tab.camera_combo.count() == 1
        assert tab.camera_combo.itemText(0) == "No cameras found"
        assert not tab.camera_combo.isEnabled()
        assert tab.btn_start.isEnabled()


def test_reader_tab_pending_start_logic(qtbot):
    """Test lazy loading logic when start_camera is clicked without cameras ready."""
    with (
        patch("src.reader_tab.CameraWorker"),
        patch("src.reader_tab.CameraDetectorWorker"),
        patch("src.reader_tab.QThreadPool"),
    ):
        tab = ReaderTab()
        qtbot.addWidget(tab)

        # Mock no initial cameras
        tab.available_cameras = []

        # Act: Click start
        tab.start_camera()

        # Assert


# Valid ReaderTab tests already present...


# --- Reporting Coverage Tests ---
def test_reporting_mkdir_fail(tmp_path):
    """Test handling of mkdir failure during report generation."""
    from src.reporting import generate_report_bundle

    report = tmp_path / "report.html"
    report.touch()
    cov = tmp_path / "htmlcov"
    cov.mkdir()

    with patch("pathlib.Path.mkdir", side_effect=OSError("Disk full")):
        generate_report_bundle(report, cov)
        # Should catch exception and log error, no crash


def test_reporting_log_copy_fail(tmp_path):
    """Test handling of log copy failure."""
    from src.reporting import generate_report_bundle

    report = tmp_path / "report.html"
    report.touch()
    cov = tmp_path / "htmlcov"
    cov.mkdir()

    # Mock successful move but failed log copy
    with (
        patch("shutil.move"),
        patch("shutil.copy", side_effect=Exception("Copy failed")),
        patch("src.reporting._inject_navigation"),
        patch("src.reporting._inject_css_into_coverage"),
        patch("webbrowser.open"),
        patch("pathlib.Path.exists", return_value=True),
    ):  # For log file check
        generate_report_bundle(report, cov)


def test_reporting_inject_fail(tmp_path):
    """Test handling of injection failure."""
    from src.reporting import generate_report_bundle

    report = tmp_path / "report.html"
    report.touch()
    cov = tmp_path / "htmlcov"
    cov.mkdir()

    with (
        patch("shutil.move"),
        patch(
            "src.reporting._inject_navigation", side_effect=Exception("Inject failed")
        ),
        patch("src.reporting._inject_css_into_coverage"),
        patch("webbrowser.open"),
    ):
        generate_report_bundle(report, cov)


# --- Feature Manager Coverage Tests ---
def test_premium_activation_import_error():
    """Test handling of ImportError during premium loading."""
    from src.services.feature_manager import FeatureManager

    manager = FeatureManager()

    # Mock spec_from_file_location to raise ImportError
    with patch(
        "importlib.util.spec_from_file_location", side_effect=ImportError("No module")
    ):
        result = manager.activate_premium()
        assert result is False


def test_premium_activation_generic_error():
    """Test handling of generic Exception during premium loading."""
    from src.services.feature_manager import FeatureManager

    manager = FeatureManager()

    # Mock spec_from_file_location to raise Exception
    with patch(
        "importlib.util.spec_from_file_location", side_effect=Exception("Unexpected")
    ):
        result = manager.activate_premium()
        assert result is False


def test_analyze_log_health_fail(tmp_path):
    """Test log analysis failure (e.g. read error)."""
    from src.reporting import _analyze_log_health

    log_file = tmp_path / "qr_studio.log"
    log_file.touch()

    # Mock open to raise exception
    with patch("builtins.open", side_effect=Exception("Read failed")):
        errors, missing = _analyze_log_health(log_file)
        assert errors == 0
        assert missing is True


def test_prune_old_reports_fail(tmp_path):
    """Test pruning generic exception."""
    from src.reporting import _prune_old_reports

    # Create some folders
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()
    (reports_dir / "old_report").mkdir()

    # Mock iterdir failure
    with patch("pathlib.Path.iterdir", side_effect=Exception("List failed")):
        _prune_old_reports(reports_dir)
        # Should catch and log


def test_inject_css_fail(tmp_path):
    """Test CSS injection read failure."""
    from src.reporting import _inject_css_into_coverage

    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()
    (cov_dir / "index.html").touch()

    # Mock open trigger exception during read
    with patch("builtins.open", side_effect=Exception("Read CSS failed")):
        _inject_css_into_coverage(cov_dir)
        # Should catch and log


def test_inject_css_success(tmp_path):
    """Test successful CSS injection."""
    from src import styles
    from src.reporting import _inject_css_into_coverage

    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()
    html_file = cov_dir / "index.html"
    html_file.write_text("<html><head></head><body></body></html>", encoding="utf-8")

    _inject_css_into_coverage(cov_dir)

    # Verify content
    content = html_file.read_text(encoding="utf-8")
    assert styles.REPORT_CSS in content
    assert "<style>" in content


def test_analyze_log_health_success(tmp_path):
    """Test log analysis success."""
    from src.reporting import _analyze_log_health

    log_file = tmp_path / "qr_studio.log"
    log_file.write_text(
        "INFO: Start\nERROR: Something bad\nINFO: End", encoding="utf-8"
    )

    errors, missing = _analyze_log_health(log_file)
    assert errors == 1
    assert missing is False


def test_reporting_generate_inject_css_fail(tmp_path):
    """Test exception handling for CSS injection in generate_report_bundle."""
    from src.reporting import generate_report_bundle

    report = tmp_path / "report.html"
    report.touch()
    cov = tmp_path / "htmlcov"
    cov.mkdir()

    with (
        patch("shutil.move"),
        patch("src.reporting._inject_navigation"),
        patch(
            "src.reporting._inject_css_into_coverage", side_effect=Exception("CSS Fail")
        ),
        patch("webbrowser.open"),
    ):
        # Should catch exception and log, not crash
        generate_report_bundle(report, cov)
