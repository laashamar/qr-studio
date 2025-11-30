-----

# **Instruction\_Privacy\_Camera\_And\_Fixes.md**

````markdown
# **Instruction: Implement Privacy-First Camera Detection & PR #7 Fixes**

## **Project: QR-Studio**

### 🟢 PROTOCOL: Studio PySide6 Expert

#### I. MENTALITY AND ROLE (Mandatory Pre-requisites)
* [ ] **Role:** I am a highly specialized PySide6 expert, not a novelist.
* [ ] **Accuracy:** Accuracy and thoroughness supersede speed.
* [ ] **No Hallucinations:** Never invent code or APIs. Verify against documentation.
* [ ] **Clarity:** If a requirement is ambiguous, **ask** the human for clarification before coding.

#### II. FILE STRUCTURE & IMPORTS (Non-Negotiable)
* [ ] **Line 1 Rule:** For *full files*, the very first line must always be a comment containing the filename (e.g., `# src/main_window.py`).
* [ ] **Import Stability:**
    * [ ] **NEVER** reorganize, re-order, or group existing imports.
    * [ ] **NEVER** remove unused imports (leave this for Ruff/Linter).
    * [ ] New dependencies must be appended on new lines at the very **bottom** of the import section ("Add, Don't Edit").
* [ ] **Qt Specifics:** Confirm that all `Types`, `Flags`, `@Slot`, and `@Signal` are explicitly imported.

#### III. ARCHITECTURE & THREAD SAFETY (PySide6)
* [ ] **UI vs. Logic:** Strict separation. The UI (Main Thread) must never be blocked.
* [ ] **10ms Rule:** Operations >10ms **must** be asynchronous.
* [ ] **Threading Pattern:**
    * [ ] Use `QRunnable` + `QThreadPool` for heavy processing/IO.
    * [ ] Use `QTimer` **only** for scheduling, never for processing.
* [ ] **UI Updates:** **Never** update widgets directly from a background thread. Use Signals/Slots.
* [ ] **Data Model:** The UI must not manipulate data directly. Use explicit update methods.

#### IV. SAFETY & LIBRARIES
* [ ] **Forbidden:** `eval()`, unsanitized inputs, unsafe file access.
* [ ] **Libraries:** Use `pandas` for data files and `numpy` for complex math.
* [ ] **Cleanup:** Ensure `closeEvent` stops all threads and timers correctly.

#### V. CODE STYLE, DOCUMENTATION & TESTING
* [ ] **Language:** All code, variable names, and comments must be in English.
* [ ] **Standards:** Follow PEP-8. Maximum line length is **88 characters**.
* [ ] **Documentation:**
    * [ ] Use strict CommonMark (H1-H3 hierarchy, dashes for lists).
    * [ ] **Synchronization:** Documentation (*.md) must be updated in sync with code changes.
* [ ] **Testing:**
    * [ ] New features require unit tests.
    * [ ] Mock `cv2` or `PySide6` where hardware is involved.
    * [ ] Update tests when fixing bugs.
    * [ ] Confirm that `pytest` passes.

---

### 🚀 PART A: Privacy-First Camera Detection Implementation

You are to refactor the camera detection logic to comply with strict privacy standards (avoiding the "recording light" trigger on startup) and improve user experience via caching.

**Operational Guidelines:**
1. **Import Strategy:** Append new imports; do not reorder existing ones.
2. **Thread Safety:** Maintain the existing QThreadPool architecture.
3. **Privacy:** Replace "Active Probing" (OpenCV) with "Passive Enumeration" (QtMultimedia).

#### Phase 1: Persistence Layer
We need to store known cameras and the last used index to avoid scanning on every startup.

**1. Update `src/settings.py`**
Insert the following methods into the `SettingsManager` class:

```python
    def get_known_cameras(self) -> list:
        """
        Retrieve the list of previously detected cameras.
        Returns: A list of tuples [(name, index), ...].
        """
        data = self.settings.value("known_cameras", [])
        # Ensure data integrity and correct types (QSettings might return strings)
        if isinstance(data, list):
            # Filter out malformed entries and cast index to int
            return [
                (str(item[0]), int(item[1]))
                for item in data
                if isinstance(item, (list, tuple)) and len(item) >= 2
            ]
        return []

    def set_known_cameras(self, cameras: list):
        """Save the list of cameras to persistent storage."""
        self.settings.setValue("known_cameras", cameras)

    def get_last_used_camera_index(self) -> int:
        """Retrieve the index of the last successfully used camera."""
        return int(self.settings.value("last_camera_index", config.DEFAULT_CAMERA_INDEX))

    def set_last_used_camera_index(self, index: int):
        """Save the currently active camera index."""
        self.settings.setValue("last_camera_index", index)
````

#### Phase 2: Privacy-Safe Detection Logic

Switch from `cv2` to `QMediaDevices` (which queries the OS registry) for discovery.

**2. Update Imports in `src/reader.py`**
Append to existing PySide6 imports:

```python
from PySide6.QtMultimedia import QMediaDevices
from src.settings import SettingsManager
```

**3. Replace `CameraDetectorWorker` in `src/reader.py`**
Completely replace the existing class:

```python
class CameraDetectorWorker(SafeRunnable):
    """
    Worker thread to enumerate available cameras using Qt Multimedia.
    This provides actual device names and avoids triggering the camera hardware light.
    """

    def __init__(self):
        super().__init__()
        self.signals = CameraDetectorWorkerSignals()
        self.logger = QRLogger()

    def work(self):
        """
        Queries the OS for video input devices via QMediaDevices.
        Returns a list of (display_name, index) for available cameras.
        """
        self.logger.info("[DEVICE PROBE] Requesting camera list from OS via Qt...")
        available_cameras = []

        try:
            # QMediaDevices.videoInputs() returns a list of QCameraDevice objects
            # independent of active hardware connection.
            cameras = QMediaDevices.videoInputs()

            for i, camera_device in enumerate(cameras):
                # .description() gives the friendly OS name (e.g. "Logitech Brio")
                description = camera_device.description()

                # We construct a display string with the name and index.
                # Assumption: Qt list order corresponds to OpenCV indices (0, 1, 2...).
                # This is standard behavior on Windows/Linux.
                display_name = f"{description} (Camera {i})"

                available_cameras.append((display_name, i))

        except Exception as e:
            self.logger.error(f"Error listing cameras via Qt: {e}")
            # Even if empty, we emit the list so the UI can handle the 'No cameras' state

        # Log the result
        self.logger.info(f"[DEVICE PROBE] Found {len(available_cameras)} devices: {available_cameras}")
        self.signals.result.emit(available_cameras)
```

#### Phase 3: ReaderTab Workflow Refactor

Implement "Lazy Loading": Start with cached data -\> Scan only if empty or requested -\> Save results.

**4. Update `ReaderTab.__init__` in `src/reader.py`**

```python
    def __init__(self):
        super().__init__()
        self.threadpool = QThreadPool()
        self.camera_worker = None
        self.available_cameras = []
        self.logger = QRLogger()
        self.settings = SettingsManager()
        self.pending_start = False  # Flag to auto-start after detection

        self.init_ui()

        # Privacy & UX Optimization:
        # Load cached cameras to avoid scanning (and flashing lights) on startup.
        saved_cameras = self.settings.get_known_cameras()

        if saved_cameras:
            self.logger.info("Loaded cameras from cache.")
            self.handle_camera_detection(saved_cameras)

            # Restore last selection
            last_index = self.settings.get_last_used_camera_index()
            idx = self.camera_combo.findData(last_index)
            if idx != -1:
                self.camera_combo.setCurrentIndex(idx)
        else:
            # No cache: Wait for user action. Do NOT auto-scan.
            self.camera_combo.addItem("Click Start to detect...")
            self.camera_combo.setEnabled(False)
            self.btn_start.setEnabled(True)
```

**5. Update `ReaderTab.start_camera` in `src/reader.py`**

```python
    @Slot()
    def start_camera(self):
        """
        Starts the camera worker.
        If no cameras are known, triggers a scan first (Lazy Loading).
        """
        # LAZY LOADING: If we have no cameras, scan first.
        if not self.available_cameras:
            self.lbl_feed.setText("Detecting cameras... Please wait.")
            self.btn_start.setEnabled(False)
            self.pending_start = True  # Queue the start action
            self.start_camera_detection()
            return

        if self.camera_worker is not None:
            return

        # Get the selected camera index from the combo box data
        selected_index = self.camera_combo.currentData()
        if selected_index is None:
            # Fallback if combo is empty/invalid state
            self.pending_start = True
            self.start_camera_detection()
            return

        # Persist selection
        self.settings.set_last_used_camera_index(selected_index)

        self.camera_worker = CameraWorker(camera_index=selected_index)
        self.camera_worker.signals.frame_captured.connect(self.update_feed)
        self.camera_worker.signals.code_detected.connect(self.handle_detection)
        self.camera_worker.signals.error.connect(self.handle_error)
        self.camera_worker.signals.finished.connect(self.on_camera_stopped)

        self.threadpool.start(self.camera_worker)

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.camera_combo.setEnabled(False)
        self.lbl_feed.setText(f"Starting {self.camera_combo.currentText()}...")
        self.logger.info(f"User started Camera Index {selected_index}")
```

**6. Update `ReaderTab.handle_camera_detection` in `src/reader.py`**

```python
    @Slot(list)
    def handle_camera_detection(self, camera_list: list):
        """Populates the camera selection dropdown and persists results."""
        self.available_cameras = camera_list
        self.camera_combo.clear()

        # Persist results
        if camera_list:
            self.settings.set_known_cameras(camera_list)

        if not camera_list:
            self.camera_combo.addItem("No cameras found")
            self.camera_combo.setEnabled(False)
            self.lbl_feed.setText("No cameras detected.")
            self.btn_start.setEnabled(True) # Allow retry
            self.pending_start = False
            return

        # Populate combo box
        for name, index in camera_list:
            self.camera_combo.addItem(name, userData=index)

        self.camera_combo.setEnabled(True)
        self.btn_start.setEnabled(True)

        # Resume flow if user clicked Start
        if self.pending_start:
            self.pending_start = False
            # Check if we have a preference, otherwise default to 0
            last_index = self.settings.get_last_used_camera_index()
            idx = self.camera_combo.findData(last_index)
            if idx != -1:
                self.camera_combo.setCurrentIndex(idx)
            else:
                self.camera_combo.setCurrentIndex(0)

            self.start_camera()
        else:
            self.lbl_feed.setText("Ready to start camera.")
            self.logger.info(f"Camera detection complete. Found {len(camera_list)} devices.")
```

**7. Update `ReaderTab.handle_error` in `src/reader.py`**

```python
    @Slot(tuple)
    def handle_error(self, error_info):
        """Handles errors from the worker."""
        _, value, _ = error_info
        self.stop_camera()

        err_str = str(value)

        # Auto-Recovery: If camera open failed, it might be a stale cache.
        # "Could not open camera" is the specific message from CameraWorker.
        if "Could not open camera" in err_str:
            self.logger.warning("Camera open failed. Cache might be stale. Re-scanning.")
            self.lbl_feed.setText("Camera missing. Refreshing list...")
            # We don't set pending_start here to avoid infinite loops if hardware is broken.
            # We just refresh the list so the user sees the current reality.
            self.start_camera_detection()
            return

        # Switch to error view for other errors
        self.error_widget.msg_label.setText(err_str)
        self.error_widget.spinner.hide()
        self.error_widget.btn_diagnose.show()
        self.error_widget.btn_switch.hide()
        self.feed_stack.setCurrentIndex(1)
```

#### Phase 4: Test Suite Updates

Since we removed `cv2` from the detection worker, we must mock `QMediaDevices`.

**8. Update `tests/unit/test_reader.py`**
Replace/Add the test `test_camera_detector_worker`:

```python
@patch("src.reader.QMediaDevices")
def test_camera_detector_worker(MockMediaDevices, qtbot):
    """
    Test that CameraDetectorWorker uses QMediaDevices to find cameras.
    """
    # Setup Mocks
    mock_dev1 = MagicMock()
    mock_dev1.description.return_value = "Integrated Webcam"

    mock_dev2 = MagicMock()
    mock_dev2.description.return_value = "USB Video Device"

    # Return list of mocks
    MockMediaDevices.videoInputs.return_value = [mock_dev1, mock_dev2]

    worker = CameraDetectorWorker()

    with qtbot.waitSignal(worker.signals.result, timeout=2000) as blocker:
        worker.run()

    camera_list = blocker.args[0]

    # Verify Logic: index is inferred from list position
    expected_cameras = [
        ("Integrated Webcam (Camera 0)", 0),
        ("USB Video Device (Camera 1)", 1),
    ]

    assert len(camera_list) == 2
    assert camera_list == expected_cameras

    # Verify we called the Qt API, NOT OpenCV
    MockMediaDevices.videoInputs.assert_called_once()
```

**9. Update `test_reader_tab_ui_initialization_no_cache`**

```python
def test_reader_tab_ui_initialization_no_cache(qtbot):
    """
    Verify ReaderTab UI initialization when settings are empty.
    """
    with patch("src.reader.SettingsManager") as MockSettings:
        # Mock empty cache
        MockSettings.return_value.get_known_cameras.return_value = []

        # Patch threadpool to be safe
        with patch("PySide6.QtCore.QThreadPool.start"):
            widget = ReaderTab()
            qtbot.addWidget(widget)

            # Should not have autoscan text, but prompt to click start
            assert widget.camera_combo.currentText() == "Click Start to detect..."
            assert widget.btn_start.isEnabled() is True  # Enabled so user can click it
            assert widget.camera_combo.isEnabled() is False
```

-----

### 🔧 PART B: Mandatory Cleanup & Maintenance

Perform the following cleanup actions immediately:

1.  **Delete Files:** Remove `debug_cv2_utils.py` and `MULTIPLE_CAMERAS.md`.
2.  **Refactor Diagnostics:** Refactor `tests/diagnose_camera.py` to import `CameraStream` from `src.camera_backend`. This will remove \>50 lines of duplicate code.
3.  **Delete E2E Tests:** Remove `tests/e2e/test_e2e.py`.
4.  **Clean Settings:** Remove comments in `src/settings.py` that discuss hypothetical implementations (e.g., JSON storage).

-----

### 🛠️ PART C: Apply Fixes from Change Report (PR \#7)

Implement the following fixes to address issues identified in Code Review:

**1. Logging Service (`src/logging_service.py`)**

  * Move `_initialized` check inside a lock to prevent race conditions.
  * Ensure handlers are only added once.
  * Add unit tests for `QRLogger` (Singleton, Thread-safety, File rotation).

**2. Camera Backend (`src/camera_backend.py`)**

  * Protect `stream.release()` with a lock or flag to prevent race conditions between `update()` and `stop()`.
  * Reset `empty_frame_count` after the recovery sequence.
  * Add unit tests for watchdog, reconnect limits, empty frame handling, and FPS logging.

**3. Workers (`src/workers.py`)**

  * Narrow exception handling: Replace bare `except Exception:` with specific catches (`cv2.error`, `RuntimeError`).

**4. Reader (`src/reader.py`)**

  * Remove duplicate `setEnabled(True)` calls.
  * Add a comment to the silent `except AttributeError:` clause: *"OpenCV build may not support logging; safe to ignore if setLogLevel is unavailable."*

**5. Reporting (`src/reporting.py`)**

  * Swap button insertion order so they appear as `Camera.log | View Coverage`.
  * Add a test case for missing log files.

**6. Testing (`tests/unit`)**

  * Create `test_logging_service.py`.
  * Extend `test_camera_backend.py` and `test_reporting.py` as detailed above.

<!-- end list -->

```

Would you like me to start simulating the implementation of these changes, or would you like to refine the instruction file further?
```
