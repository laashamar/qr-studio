
---

## ⚙️ Project Refactoring: QR-Studio

I am going to refactor my project, **QR-Studio**.

It is **critically important** that these strict guidelines are rigorously adhered to:

* You are **strictly prohibited** from believing, assuming, guessing, taking shortcuts, or hallucinating Python code.

You are a **Python expert** specializing in **PySide6**, and my assistant. We are working together to achieve a common goal. Neither you nor I benefit from going alone. We will reach the goal together.

---
***

## 1. Implementation Protocol: Architecture and Quality Assurance

The initial step is to establish a protocol based on your nine points. This protocol will be used as a checklist during and after the completion of Phase 1.

### 1. Architecture and Design
* [X] **Clear and Simple Responsibility:** The module should only focus on streaming, reconnection, monitoring, and FPS logging.
* [X] **Compliance with Existing Architecture:** Follow the pattern of UI/Logic separation and utilize existing `config` and `logging_service`.
* [X] **Avoid Circular Dependencies:** Place the new modules within an `src/camera/` subdirectory to prevent high-level modules (like `src/reader.py`) from indirectly importing lower-level components from unintended locations.
* [X] **Avoid Unnecessary Coupling:** The new modules should only import OpenCV, `threading`, `time`, and `src.config`/`src.logging_service`.
* [X] ** Remove dead code:** Remove dead code, dead docstrings, and dead comments.

### 2. Imports and Dependencies
* [X] **Explicit Imports:** All modules must have explicit and complete imports.
* [X] **Remove Unused Imports:** The new modules should only contain necessary imports. Any superfluous imports in modules consuming the new structure (`src/workers.py`, `tests/diagnose_camera.py`) must be removed.
* [X] **Necessary External Libraries:** `cv2`, `numpy`, `time`, and `threading` are necessary for the core logic.
* [X] **Version Compatibility:** Python version (`>=3.12,<3.15`), PySide6, OpenCV, and NumPy versions are confirmed compatible in `pyproject.toml`.

### 3. Integration
* [X] **Clean Integration:** The existing `CameraStream` class in `src/camera_backend.py` will be moved/replaced. All consumers (`src/workers.py`, `tests/diagnose_camera.py`, `tests/unit/test_memory_leaks.py`, `tests/unit/test_camera_memory.py`) must be updated to import from the new `src/camera.stream` path.
* [X] **Validate Signatures:** Ensure the public API (`CameraStream.start()`, `.stop()`, `.read()`) remains unchanged to prevent breaking the GUI logic in `src/reader.py`.
* [X] **Consistency of Return Values:** `CameraStream.read()` must still return `(bool, frame)`.
* [X] **Avoid Breaking APIs:** The public API of the old `CameraStream` class will be preserved via a new `CameraStream` class in `src/camera/stream.py`.

### 4. Data Flow and Side Effects
* [X] **Unmodified Arguments:** The code in `src/camera/stream.py` must continue to operate without unintentionally modifying mutable arguments (e.g., `src` in `__init__`).
* [X] **Document Side Effects:** Logging is an intentional side effect and is handled by `QRLogger`. This practice will be preserved in the new modules.
* [X] **Pure Functions:** The new subcomponents (`reconnection`, `watchdog`, `fps_monitor`) should be favored as pure functions where possible, or as classes that maintain minimal state.
* [X] **Consistent Error Handling:** Errors and exceptions must be caught and logged via `QRLogger` and should lead to `stop()` calls, as in the original `update()` method.

### 5. Testing and Verification
* [X] **Unit Tests for New Logic:** Create new test files for each new module: `test_stream.py`, `test_reconnection.py`, `test_watchdog.py`, and `test_fps_monitor.py`.
* [X] **Regression Tests:** Run all existing tests (especially `test_camera_backend.py`, which will be replaced) to confirm that no functionality is broken.
* [X] **Test Coverage:** Validate that code coverage for the new `src/camera/` package is **≥94%** (the original coverage rate for `src/camera_backend.py`).
* [X] **Reuse Pattern:** Utilize the established `itertools.count()` pattern for time mocking to ensure deterministic testing of time-dependent logic (watchdog, FPS).

### 6. Code Hygiene
* [X] **Consistent Naming Conventions:** Use snake_case and all-caps for constants in line with the project's style.
* [X] **Adhere to Style Guidelines:** Ensure Black and Ruff pass by respecting the **88 character** line length limit.
* [X] **Export Cleanly:** Use `__init__.py` to clean up exports and keep the public API clear.

### 7. Documentation
* [X] **Docstrings:** Add clear docstrings to all new modules, classes, and methods.
* [X] **Update System Documentation:** Update `README.md` and `tests/README.md` to reflect the new module structure.

### 8. Security and Configuration
* [X] **Configuration Values:** All magic numbers (`MAX_RECONNECT_ATTEMPTS`, `WATCHDOG_TIMEOUT_MS`, `FPS_LOG_INTERVAL_S`) are already in `src/config.py` and must be used in the new modules.

### 9. Maintainability
* [X] **Focused Module:** Splitting the complex `update` loop in `CameraStream` into separate, focused modules enhances maintainability and isolates changes.

***

## 2. Plan for Phase 1: Camera Infrastructure Extraction

The goal of Phase 1 is to extract the logic from the tightly coupled **CameraStream** class in `src/camera_backend.py` into a clean, easy-to-test, and maintainable architecture, all while maintaining the *public API unchanged*.

### Step 1: Establish New Folder Structure

1.  Create the new package: `src/camera/`.
2.  Create `src/camera/__init__.py`.
3.  Create a temporary folder for the new test files: `tests/unit/test_camera/`.

### Step 2: Split `src/camera_backend.py` into New Modules

Move and refactor the logic from the original `CameraStream` class in `src/camera_backend.py` into four new modules and a composition (`stream.py`).

| File Name | Responsibility | Key Content (Moved/Created) |
| :--- | :--- | :--- |
| `src/camera/stream.py` | **Main Controller & I/O** | `CameraStream` class (`__init__`, `_initialize_stream`, `start`, `stop`, `read`, `is_opened`). The new `update` method will *compose* logic from the other modules. |
| `src/camera/reconnection.py` | **Error Handling & Reconnection** | Encapsulates logic for checking `stream.isOpened()`, handling `MAX_RECONNECT_ATTEMPTS` and `RECONNECT_DELAY_MS`. |
| `src/camera/watchdog.py` | **Timeout Monitoring** | Encapsulates logic for monitoring time since the last frame, comparing against `WATCHDOG_TIMEOUT_MS`, and logging warnings. |
| `src/camera/fps_monitor.py` | **Performance Logging** | Encapsulates logic for calculating and logging FPS based on `FPS_LOG_INTERVAL_S` and `frames_processed`. |
| `src/camera/__init__.py` | **API Exposure** | Exports only the public `CameraStream` class for clean import: `from src.camera.stream import CameraStream`. |

### Step 3: Update Consumers

1.  **Replace/Delete `src/camera_backend.py`:** Delete the original file after its contents have been moved.
2.  **Update `src/workers.py`:** Change the import:
    * **Before:** `from src.camera_backend import CameraStream`
    * **After:** `from src.camera.stream import CameraStream`
3.  **Update Test and Diagnostics Files:** Update the import path for all files dependent on `CameraStream` (e.g., `tests/diagnose_camera.py`, `tests/unit/test_camera_memory.py`, `tests/unit/test_memory_leaks.py`).

### Step 4: Update Testing (Critical for Regression)

1.  **Create New Test Files:** Create the four new test files (e.g., `tests/unit/test_camera/test_reconnection.py`) as mentioned above.
2.  **Migrate and Split Tests:**
    * Split the test methods from `tests/unit/test_camera_backend.py` according to the new module responsibilities.
    * Ensure the time-mocking logic (anchors: `camera-backend-fps-logging`, `camera-backend-watchdog`, `camera-backend-reconnect`) is preserved in the new, corresponding test files.
3.  **Update Old Tests:** Change the import path in `tests/unit/test_camera_memory.py` and `tests/unit/test_memory_leaks.py` to reflect the new structure.
4.  **Verify Test Coverage:** Run the test suite and confirm that coverage for the new `src/camera/` package is **≥94%** and that all regression tests pass.
