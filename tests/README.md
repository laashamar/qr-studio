# Test Environment Review

## Overview

The QR Studio test suite is built using **pytest** and **pytest-qt**. It is structured to verify both individual components (Unit Tests) and the interaction between UI elements (Integration Tests).

## Adding New Tests

- Patch at the module-under-test import path (not the library root).
- Use `qtbot` and `waitSignal(s)` instead of `time.sleep`.
- Patch threads (`QThreadPool.start`), time (`time.time/sleep`), and hardware (OpenCV, media devices) — not core UI logic.
- Use `tmp_path` for all filesystem writes/reads; never touch real user dirs.
- Avoid global state: reset singletons and clear handlers between tests.
- Prefer `autospec=True`/`spec=True` on mocks to catch typos.
- Keep tests focused; assert both results and key interactions (`assert_called_once`).
- Extract repeated setup into fixtures; parametrize edge cases.
- Ensure headless safety: patch `QFileDialog`, `QMessageBox`, `QClipboard` as needed.
- Always `qtbot.addWidget(widget)` so teardown is handled correctly.

## Structure

The `tests/` directory is organized as follows:

- **`unit/`**: Contains tests for individual modules (`src/generator.py`, `src/reader.py`, etc.). These tests heavily rely on mocking to isolate the component under test.
- **`integration/`**: Contains tests that verify the interaction between multiple components, primarily focusing on the main window and tab switching logic.
- **`conftest.py`**: Global configuration. It handles:
  - `sys.path` setup.
  - `QApplication` fixture (lazy initialization).
  - Environment configuration (headless mode for CI).
  - Post-test report generation and bundling.

## Mocking Strategy

This project relies on deterministic, CI-friendly tests. We mock hardware, GUI dialogs, external processes, and slow/unsafe paths to keep tests fast and stable.

### Goals

- Isolation: Test one component at a time without real hardware/OS side effects.
- Determinism: No flakiness from timers, threads, or I/O.
- CI-safe: All tests run headless (`QT_QPA_PLATFORM=offscreen`) with no devices required.

### Tooling

- `unittest.mock` (`patch`, `MagicMock`) for patching imports and objects.
- `pytest-qt` (`qtbot`) for Qt widgets and signal synchronization.
- Pytest fixtures: `tmp_path`, `caplog`, custom fixtures in test modules.

### What We Mock (with examples)

- Camera & OpenCV
  - `cv2.VideoCapture` to simulate open/read failures and frames.
  - `cv2.QRCodeDetector` for QR detection results.
  - Example (from `tests/unit/test_reader.py`):

    ```python
    with patch("src.reader.cv2") as mock_cv2:
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.read.side_effect = [(True, dummy_frame), (False, None)]
        mock_cv2.VideoCapture.return_value = mock_cap
    ```

- Qt/GUI Integration
  - `QThreadPool.start` to avoid spinning real threads; use `qtbot.waitSignal` to sync.
  - `QFileDialog` and `QMessageBox` to avoid native dialogs.
  - `QClipboard` to avoid interacting with the system clipboard.
  - Example:

    ```python
    with patch.object(widget.threadpool, "start") as mock_start:
        widget.on_start_clicked()
        mock_start.assert_called_once()
    ```

- Filesystem, Paths, and Environment
  - Redirect app/data directories to `tmp_path`.
  - Patch `config.USER_DATA_DIR`, `config.LOG_DIR` during reporting tests.
  - Example (from `tests/unit/test_reporting.py`):

    ```python
    with patch("src.reporting.config.USER_DATA_DIR", new=tmp_path/"app_data"):
        ...
    ```

- External Processes
  - `webbrowser.open` to prevent launching a browser.
  - Example:

    ```python
    with patch("src.reporting.webbrowser.open") as mock_open:
        open_in_browser(report_path)
        mock_open.assert_called_once()
    ```

  ### Cross-References (Examples in Repo)

  - OpenCV/Camera mocking (CI-safe): `tests/unit/test_reader.py` (e.g., lines ~39-95, 117-141) patches `src.reader.cv2` and `QRCodeDetector`.
  - Media device discovery: `tests/unit/test_reader.py` (lines ~141-177) patches `src.reader.QMediaDevices`.
  - Qt dialogs and threads: `tests/unit/test_image_reader.py` (lines ~24-69, 103-130) patches `QFileDialog`, `QMessageBox`, `QGuiApplication.clipboard`; `tests/unit/test_reader.py` patches `QThreadPool.start`.
  - Generator workers orchestration: `tests/unit/test_generator.py` (lines ~71-93, 122-132) patches `QRGeneratorWorker`, `QRSaverWorker`, and `QFileDialog.getSaveFileName`.
  - Reporting side-effects: `tests/unit/test_reporting.py` (lines ~17-24, 38, 82, 107, 147, 173, 178) patches config dirs, CSS, logger, and `webbrowser.open`.
  - Logging setup isolation: `tests/unit/test_logging_service.py` (lines ~60-85) patches `RotatingFileHandler` and `config.LOG_DIR`.
  - Camera backend timing: `tests/unit/test_stream.py` patches `cv2.VideoCapture` and time to avoid real delays; module-specific tests live in `tests/unit/test_reconnection.py`, `tests/unit/test_watchdog.py`, and `tests/unit/test_fps_monitor.py`.
  - Help URL handling: `tests/test_generator_help.py` patches `QDesktopServices.openUrl`.

### Patching Correctly (where to patch)

- Always patch on the module-under-test import path, not the library root. For example:
  - ✅ `patch("src.reader.cv2.VideoCapture")`
  - ❌ `patch("cv2.VideoCapture")`
  This ensures the object used by the code under test is replaced.

### Threading and Signals

- Avoid `sleep` in tests. Prefer `qtbot.waitSignal(worker.signals.finished)`.
- Mock thread creation (`QThreadPool.start`) and drive the code path by emitting signals manually when needed.

### Mocking QR Generation (Segno) and Workers

Two common strategies are used for the generator pipeline:

#### Strategy 1: Mock the worker classes to avoid running background tasks

```python
from unittest.mock import patch

with patch("src.generator.QRGeneratorWorker") as MockGen:
  widget.schedule_preview_refresh()
  MockGen.assert_called_once()  # No thread actually started

with patch("src.generator.QRSaverWorker") as MockSave:
  widget.current_qr = MagicMock()
  widget.save_qr()
  MockSave.assert_called_once()
```

#### Strategy 2: Mock Segno directly when testing pure generation logic

Patch where Segno is imported by the module under test:

```python
from unittest.mock import MagicMock, patch

# When testing src.generator
with patch("src.generator.segno.make") as mock_make:
  mock_qr = MagicMock()
  mock_make.return_value = mock_qr
  # Trigger code path that calls segno.make(...)
  # Assert downstream interactions on mock_qr (e.g., save, to_pil, save_as_svg)

# When testing src.workers generation logic
with patch("src.workers.segno.make") as mock_make:
  mock_make.return_value = MagicMock()
  # Instantiate QRGeneratorWorker and call execute()/run()
```

Notes:

- Prefer mocking workers in UI tests and mocking Segno in unit tests targeting generation specifics.
- For saver tests, prefer real filesystem via `tmp_path` and a real `segno.make(...)` object to validate SVG output, as done in `tests/unit/test_workers.py`.

### Content Builders and Segno Helpers

Since Phase 2 (content builder extraction), QR content construction for WiFi, vCard, Email, Phone, and SMS has been delegated to `src/content_builder.py`. The `GeneratorTab` now retrieves builders from the `CONTENT_BUILDERS` registry and calls `builder.build(data)`.

**Key Testing Pattern:**

When testing generator UI logic that triggers content building, patch the helpers at their new import location:

```python
from unittest.mock import patch

# Test WiFi QR generation in GeneratorTab
with patch("src.content_builder.helpers.make_wifi_data", return_value="WIFI:..."):
    with patch("src.generator.QRGeneratorWorker") as MockWorker:
        generator.schedule_preview_refresh()
        MockWorker.assert_called_once()
        # Verify the content passed to the worker came from the builder

# Test email fallback behavior (AttributeError → mailto:)
with patch("src.content_builder.helpers.make_make_email_data", side_effect=AttributeError()):
    builder = CONTENT_BUILDERS[config.QR_TYPE_EMAIL]
    content = builder.build({"email": "test@example.com"})
    assert content == "mailto:test@example.com"
```

**What to Mock:**

- `src.content_builder.helpers.make_wifi_data` for WiFi content
- `src.content_builder.helpers.make_vcard_data` for vCard content
- `src.content_builder.helpers.make_make_email_data` for email content (with fallback testing)

**What NOT to Mock:**

- Phone and SMS builders use simple string formatting (`tel:`, `sms:`), so no helpers are involved—test them directly.

**Cross-References:**

- Content builder unit tests: `tests/unit/test_content_builder.py` (lines 1-58)
- Generator tests with updated patches: `tests/unit/test_generator.py` (line 96), `tests/unit/test_generator_extra.py` (lines 39, 53)
- Builder registry and implementations: `src/content_builder.py`

This pattern ensures that:

1. UI tests verify delegation to the registry without coupling to helper implementation
2. Builder unit tests verify helper usage and fallback behavior in isolation
3. Patch paths remain correct after architectural refactoring

### Fixtures We Reuse

- `qtbot`: Provided by `pytest-qt`, manages widgets and waits for signals.
- `tmp_path`: Per-test temporary directory for file I/O.
- Custom fixtures in tests:
  - `mock_cv2` (reader tests): patches `src.reader.cv2` globally.
  - `mock_platformdirs` (reporting tests): redirects user data directories to `tmp_path`.
  - `mock_webbrowser` (reporting tests): captures calls to open the report.

### Do’s and Don’ts

- Do patch at the boundary of the unit under test.
- Do assert interactions (e.g., `assert_called_once`) to verify behavior.
- Do use `tmp_path` for all file creation; never write to real user directories.
- Don’t start real threads or access hardware.
- Don’t rely on wall-clock time; prefer signals and synchronous hooks.

## Troubleshooting Mocks

- Patch target mismatch
  - Symptom: Patch has no effect; real object is still used.
  - Fix: Patch on the module-under-test import path, not the library root.
    - Camera: use `patch("src.reader.cv2.VideoCapture")` (see anchors: `camera-worker-success`, `camera-backend-mock-capture`).
    - Segno: use `patch("src.generator.segno.make")` or `patch("src.workers.segno.make")` based on target.

- Qt timing and signals
  - Symptom: Intermittent failures or timeouts.
  - Fix: Replace sleeps with `qtbot.waitSignal(...)`/`qtbot.waitSignals([...])`; ensure the worker emits signals or simulate them.
    - See anchors: `camera-worker-success`, `reader-tab-diagnostics`.

- Thread leaks / crashes on teardown
  - Symptom: Heap corruption or crashes during widget cleanup.
  - Fix: Patch `QThreadPool.start` and drive lifecycle via UI methods; avoid starting real threads in tests.
    - See anchors: `reader-tab-start-stop-threadpool`.

- Native dialogs blocking CI
  - Symptom: Test hangs at file/save dialog.
  - Fix: Patch `QFileDialog.getOpenFileName` / `getSaveFileName` on the module under test and return deterministic paths.
    - See anchors: `image-reader-open-success`, `generator-save-qr`.

- Time-dependent logic
  - Symptom: Tests run slowly or stall watchdog/fps code.
  - Fix: Patch `time.time` (and `time.sleep`) and drive time via generators or `itertools.count`.
    - See anchors: `camera-backend-reconnect`, `camera-backend-fps-logging`.

- OpenCV frame data for QImage
  - Symptom: QImage errors or invalid pixmap.
  - Fix: Use a real `numpy` array (with `shape` and `data`) for RGB images instead of a plain `MagicMock`.
    - See anchor: `camera-worker-success`, `image-reader-open-success`.

- Singleton state bleeding between tests
  - Symptom: Multiple handlers or unexpected logger behavior.
  - Fix: Reset singletons in a fixture; clear handlers between tests.
    - See anchor: `logging-reset-singleton`.

- Logging/webbrowser side-effects
  - Symptom: Browser opens or logs pollute output.
  - Fix: Patch `webbrowser.open` and the `logger` used by the module under test.
    - See anchors: `reporting-mock-webbrowser`, `reporting-prune-old`.

- Stronger mocks
  - Tip: Use `spec=True` or `autospec=True` where feasible to catch misspelled attributes on mocks.

## Strengths

### 1. Robust UI Testing with `pytest-qt`

The project makes excellent use of `pytest-qt` (`qtbot`) to interact with PySide6 widgets. This allows for:

- Simulating user input (clicks, key presses).
- Waiting for signals (`qtbot.waitSignal`) to test asynchronous logic without `time.sleep()`.
- Verifying UI state changes (e.g., label text updates, button enablement).

### 2. CI-Friendly Hardware Mocking

The `src/reader.py` tests (`tests/unit/test_reader.py`) demonstrate a strong pattern for testing hardware-dependent code in a CI environment. By mocking `cv2.VideoCapture` and `QMediaDevices`, the tests can simulate camera behavior (success, failure, detection) without physical hardware.

### 3. Automated Reporting Pipeline

The `conftest.py` includes a custom hook `pytest_terminal_summary` that automatically bundles the HTML test report and coverage report into a timestamped folder in the user's AppData directory. This ensures a history of test runs is preserved for analysis.

### 4. Clear Separation of Concerns

Unit tests are strictly separated from integration tests. This makes it easier to identify whether a failure is due to a logic error within a component or a contract violation between components.

## Weaknesses & Areas for Improvement

### 1. Code Coverage

- **Current Status:** ~93% (Target: 80%)
- **Analysis:** Coverage is excellent across the board, exceeding the 80% target. Most modules have >90% coverage.
- **Recommendation:** Maintain this high standard. Focus on edge cases in `src/reader.py` (87%) and `src/reporting.py` (83%).

### 2. Complexity of `test_reader.py`

- **Issue:** The tests for `ReaderTab` require extensive patching of `start_camera_detection` and `SettingsManager` to prevent real threads from spawning. This suggests that the `ReaderTab` class might be too coupled to its workers.
- **Recommendation:** Refactor `ReaderTab` to accept a "worker factory" or use dependency injection, making it easier to swap in mock workers without monkey-patching.

### 3. Missing End-to-End (E2E) Tests

- **Issue:** There is an `e2e` directory, but it appears unused.
- **Recommendation:** Implement true E2E tests that launch the full application process and interact with it as a black box, verifying the entire workflow from launch to shutdown.

### 4. Fragile Layout Tests

- **Issue:** `test_main_window_resize` failed when the window size was too small, indicating that layout constraints (minimum size) were not accounted for.
- **Recommendation:** Avoid testing specific pixel values unless necessary. Test for *relative* layout behavior or ensure test values respect minimum size constraints.

## Configuration

The test environment is configured via `pyproject.toml`:

- **Plugins:** `pytest-qt`, `pytest-cov`, `pytest-html`.
- **Environment Variables:** `QT_QPA_PLATFORM=offscreen` is set in `conftest.py` to allow running tests without a display server.

## Conclusion

The test environment is well-structured and capable. The primary focus for the immediate future should be increasing code coverage and reducing the complexity of the hardware-related tests through refactoring.
