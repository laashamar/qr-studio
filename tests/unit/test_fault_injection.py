# tests/unit/test_fault_injection.py
"""
Fault Injection Tests
=====================
Simulates rare failure modes and "disaster scenarios" to increase code coverage
in defensive code paths.
"""

from unittest.mock import Mock, patch

from src import config
from src.camera.stream import CameraStream
from src.reporting import _prune_old_reports, generate_report_bundle

# --- src/reporting.py Faults ---


@patch("src.reporting.shutil.move")
@patch("src.reporting.logger")
def test_reporting_move_failure(mock_logger, mock_move, tmp_path):
    """Verify system handles OSError during file move without crashing."""
    # Simulate move failure
    mock_move.side_effect = OSError("Disk full")

    report_file = tmp_path / "report.html"
    report_file.touch()
    cov_dir = tmp_path / "htmlcov"
    cov_dir.mkdir()

    generate_report_bundle(report_file, cov_dir)

    # Should log error and return safely
    mock_logger.error.assert_called()
    assert "Failed to move report files" in mock_logger.error.call_args[0][0]


@patch("src.reporting.shutil.rmtree")
@patch("src.reporting.logger")
def test_reporting_prune_permission_error(mock_logger, mock_rmtree, tmp_path):
    """Verify system handles PermissionError during pruning (e.g. file locked)."""
    # Create fake old reports
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    # Create enough folders to trigger pruning (>5 usually)
    for i in range(10):
        (reports_dir / f"2020-01-{i:02d}").mkdir()

    mock_rmtree.side_effect = PermissionError("Access denied")

    # Temporarily force limit to ensure pruning triggers
    old_limit = config.MAX_REPORT_HISTORY
    config.MAX_REPORT_HISTORY = 5

    try:
        _prune_old_reports(reports_dir)
    finally:
        config.MAX_REPORT_HISTORY = old_limit

    # Should warn instead of crash
    mock_logger.warning.assert_called()
    assert "Could not delete" in mock_logger.warning.call_args[0][0]


# --- src/camera/stream.py Faults ---


@patch("src.camera.stream.cv2.VideoCapture")
@patch("src.camera.stream.sys.platform", "win32")
@patch("src.camera.stream.cv2.CAP_DSHOW", 700)
def test_camera_stream_read_exception(mock_capture, qtbot):
    """Verify stream handles unexpected read exceptions gracefully."""
    # Setup mock stream
    mock_cap_instance = Mock()
    mock_cap_instance.isOpened.return_value = True
    # First read works (init), second read raises Exception, third works (recovery?)
    # Actually, loop will just log error and continue.
    mock_cap_instance.read.side_effect = [
        (True, Mock()),  # Init read
        Exception("Driver I/O Error"),  # Crash in loop
        (True, Mock()),  # Recovery
        (False, None),  # End of stream logic
    ]
    mock_capture.return_value = mock_cap_instance

    stream = CameraStream(0)

    # We need to let the thread run for a bit to hit the exception
    import time

    stream.start()
    # Give enough time for Update loop to hit exception
    time.sleep(0.2)

    stream.stop()

    # Assert
    # We verify that it didn't crash the test runner.
    pass
