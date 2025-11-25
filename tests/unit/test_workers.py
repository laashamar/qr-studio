# test_workers.py

"""
Unit tests for asynchronous workers (QRunnable).
Verifies signal emission, error handling, and logic execution.
"""

import os

import segno

from src.workers import QRGeneratorWorker, QRSaverWorker


def test_qr_generator_worker_success(qtbot):
    """
    Test that QRGeneratorWorker produces a valid result signal.
    """
    # Setup
    content = "https://example.com"
    error_level = "M"
    scale = 5
    border = 2

    worker = QRGeneratorWorker(content, error_level, scale, border)

    # Watch for the result signal
    with qtbot.waitSignal(worker.signals.result, timeout=1000) as blocker:
        # Run directly to verify logic without thread scheduling overhead
        worker.run()

    # Assertions
    # Result should be a tuple (png_bytes, qr_object)
    result = blocker.args[0]
    assert len(result) == 2
    png_data, qr_obj = result

    assert isinstance(png_data, bytes)
    assert len(png_data) > 0
    assert isinstance(qr_obj, segno.QRCode)
    # Removed assertion; segno.QRCode objects do not expose raw content directly.


def test_qr_generator_worker_error(qtbot):
    """
    Test that QRGeneratorWorker emits an error signal on failure.
    We provoke this by passing invalid data to segno.
    """
    # Force error: passing None crashes str processing in segno/worker logic.

    worker = QRGeneratorWorker(None, "M", 10, 4)  # type: ignore

    with qtbot.waitSignal(worker.signals.error, timeout=1000) as blocker:
        worker.run()

    # Assertions
    error_info = blocker.args[0]
    # Check that we got a tuple (exctype, value, traceback)
    assert len(error_info) == 3
    assert error_info[0] is not None  # Exception type


def test_qr_saver_worker_success(tmp_path, qtbot):
    """
    Test that QRSaverWorker saves a file and emits success.
    Uses pytest's tmp_path fixture for file isolation.
    """
    # Setup
    content = "Data to save"
    qr = segno.make(content)
    file_name = "test_qr.png"
    file_path = tmp_path / file_name
    scale = 5
    border = 2

    worker = QRSaverWorker(qr, str(file_path), scale, border)

    with qtbot.waitSignal(worker.signals.result, timeout=1000) as blocker:
        worker.run()

    # Assertions
    saved_path = blocker.args[0]
    assert saved_path == str(file_path)
    assert os.path.exists(saved_path)
    assert os.path.getsize(saved_path) > 0


def test_qr_saver_worker_error(qtbot):
    """
    Test that QRSaverWorker handles I/O errors (e.g., invalid path).
    """
    content = "Data"
    qr = segno.make(content)
    # Use a directory path as filename to trigger IsADirectoryError or PermissionError
    invalid_path = "/"

    worker = QRSaverWorker(qr, invalid_path, 10, 4)

    with qtbot.waitSignal(worker.signals.error, timeout=1000) as blocker:
        worker.run()

    error_info = blocker.args[0]
    assert error_info[0] is not None
