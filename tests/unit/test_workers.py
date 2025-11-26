# tests/unit/test_workers.py

"""
Unit tests for background workers (QRunnable).
Tests logic execution and signal emission without full UI instantiation.
"""

from src.workers import QRGeneratorWorker, QRSaverWorker


def test_generator_worker_valid_data(qtbot):
    """
    Ensure QRGeneratorWorker emits a result with valid bytes and a Segno object.
    """
    worker = QRGeneratorWorker(
        content="https://example.com", error_level="H", scale=5, border=1
    )

    with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
        worker.run()

    # Result signature: (png_data: bytes, qr_object: object)
    result = blocker.args[0]
    png_data, qr_obj = result

    assert isinstance(png_data, bytes)
    assert len(png_data) > 0
    assert qr_obj is not None


def test_generator_worker_handles_exception(qtbot):
    """
    Ensure QRGeneratorWorker emits an error signal when processing fails.
    Passing 'None' as content should trigger a library error in Segno.
    """
    worker = QRGeneratorWorker(
        content=None,  # Invalid content to provoke error
        error_level="M",
        scale=5,
        border=1,
    )

    with qtbot.waitSignal(worker.signals.error, timeout=2000) as blocker:
        worker.run()

    error_payload = blocker.args[0]
    # Expecting (ExceptionType, ExceptionValue, TracebackString)
    assert len(error_payload) == 3
    assert error_payload[0] is not None


def test_saver_worker_saves_file(qtbot, tmp_path):
    """
    Ensure QRSaverWorker writes to disk and emits the path.
    """
    # 1. Generate a valid QR object first
    import segno

    qr = segno.make("Test Save")

    # 2. Setup Saver Worker
    save_path = tmp_path / "test_qr.svg"
    worker = QRSaverWorker(qr_object=qr, file_path=str(save_path), scale=10, border=2)

    with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
        worker.run()

    # 3. Validation
    emitted_path = blocker.args[0]
    assert emitted_path == str(save_path)
    assert save_path.exists()
    assert save_path.stat().st_size > 0
