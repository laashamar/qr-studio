# tests/unit/test_threadpool_cleanup.py

import gc
import weakref

from PySide6.QtCore import QCoreApplication

from src.generator import GeneratorTab


def test_generator_threadpool_cleanup(qtbot, memory_tracker):
    generator = GeneratorTab()
    qtbot.addWidget(generator)

    worker_refs = []

    for i in range(15):
        content = f"https://example.com/real-{i}"
        generator.text_input.setPlainText(content)
        generator.schedule_preview_refresh()
        QCoreApplication.processEvents()

    # Ensure any pending tasks complete, then teardown widget
    generator.deleteLater()
    QCoreApplication.processEvents()
    gc.collect()

    # If GeneratorTab tracks its workers, weakref them
    if hasattr(generator, "workers"):
        worker_refs = [weakref.ref(w) for w in generator.workers]

    collected_workers = (
        sum(1 for ref in worker_refs if ref() is None) if worker_refs else None
    )
    if collected_workers is not None:
        assert collected_workers >= int(
            0.8 * len(worker_refs)
        ), "Threadpool workers retained unexpectedly"

    mem = memory_tracker.diff()
    # Smaller bound because fewer iterations; adjust with empirical results
    assert (
        mem < 6 * 1024 * 1024
    ), f"Threadpool residual memory too high: {mem / 1024 / 1024:.2f} MB"
