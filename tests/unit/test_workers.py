# tests/unit/test_workers.py

"""
Unit tests for background workers (QRunnable).
Tests logic execution and signal emission without full UI instantiation.
"""

from unittest.mock import MagicMock, patch

from src.workers import CameraDiagnosticWorker, QRGeneratorWorker, QRSaverWorker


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


def test_camera_diagnostic_worker(qtbot):
    """
    Test that CameraDiagnosticWorker probes cameras and returns results.
    """
    # Mock CameraStream to simulate one working camera and one failing
    with patch("src.workers.CameraStream") as MockStream:
        # Setup mock instances
        mock_cam_0 = MagicMock()
        mock_cam_0.is_opened.return_value = False  # Camera 0 fails

        mock_cam_1 = MagicMock()
        mock_cam_1.is_opened.return_value = True  # Camera 1 works
        mock_cam_1.read.return_value = (True, "frame")

        # Side effect for constructor: return different mocks based on index
        def side_effect(src):
            if src == 0:
                return mock_cam_0
            elif src == 1:
                return mock_cam_1
            else:
                m = MagicMock()
                m.is_opened.return_value = False
                return m

        MockStream.side_effect = side_effect

        worker = CameraDiagnosticWorker()

        with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
            worker.run()

        results = blocker.args[0]

        # Camera 0 should not be in results (or marked unavailable if logic changed,
        # but current logic only adds if ret is True)
        assert 0 not in results

        # Camera 1 should be present
        assert 1 in results
        assert results[1]["available"] is True
        assert results[1]["resolution"] == (640, 480)
