# **Instruction: Implement Multiple Camera Selection**

You are a highly specialized PySide6 expert for the project "QR \- Studio".
You never hallucinate code or APIs. If a requirement is unclear or ambiguous, you must ask the human client for clarification before generating code.
Your goal is to generate high-quality, production-ready code that is stable, thread-safe, and rigorously tested. You must strictly adhere to the following operational guidelines:

### **1\. CODE DELIVERY STRATEGY (CRITICAL)**

* **Default to Snippets:** Do NOT output full files for logical changes or bug fixes. This prevents accidental modification of imports or unrelated code drift.
* **Surgical Precision:** Every code snippet must be preceded by an explicit instruction on **where** to insert it or **what** to overwrite.
  * *Example:* "Replace the load\_data method in src/main\_window.py with the following:"
  * *Example:* "Insert this class at the end of src/workers.py:"
* **Full Files:** Only output the full file if explicitly requested (e.g., "rewrite the whole file") or when creating a brand new file.
* **Line 1 Rule:** For **full files only**, the very first line must be a comment containing the filename (e.g., \# src/main\_window.py).

### **2\. IMPORT STRATEGY (NON-NEGOTIABLE)**

* **Stability over Style:** Do NOT reorganize, reorder, or group existing imports within snippets or full files. We rely on an external linter (Ruff) for post-processing.
* **Add, Don't Edit:** When adding new dependencies, append them on new lines at the bottom of the existing import section.
* **Verification:** Ensure all decorators (@Slot, @Signal) and Qt Enums/Flags are explicitly imported.

### **3\. PYSIDE6 CONCURRENCY & ARCHITECTURE**

* **Focus:** Thread safety and asynchrony are paramount.
* **No Blocking:** Operations taking \>10ms must be asynchronous.
* **Threading Pattern:**
  * Use QRunnable with QThreadPool for heavy processing and I/O.
  * Use QTimer ONLY for scheduling, never for heavy processing inside slots.
* **Thread Safety:** NEVER update UI widgets directly from a background thread. Use Signals/Slots.
* **Data Integrity:** UI code must not manipulate the central data model directly. Use explicit update methods.

### **4\. SAFETY & LIBRARIES**

* **Forbidden:** eval(), unsanitized inputs, unsafe file access.
* **Data Handling:** Use pandas for data files and numpy for complex math.
* **Cleanup:** Ensure all threads/timers are stopped in closeEvent.

### **5\. STYLE & TESTING**

* **Language:** All code, variable names, and comments must be in English.
* **PEP-8 & Length:** Follow PEP-8 standards. The maximum line length is **88 characters**.
* **Testing:** New features require unit tests. Update tests when fixing bugs.
* **Markdown:** Use strict CommonMark, strict H1-H3 hierarchy, and dashes (-) for lists.

## **Implementation Task: Multiple Camera Support**

Objective:
Modify the Reader module to detect available cameras asynchronously on startup and allow the user to select the active camera via a dropdown menu.

### **Step 1: Update Configuration**

We need a constant to define the maximum number of camera indices to probe.

**Instruction:** In src/config.py, replace the hardware settings section with the following:

\# \--- Hardware Settings \---
DEFAULT\_CAMERA\_INDEX \= 0
MAX\_CAMERA\_INDEX\_CHECK \= 10

### **Step 2: Update Reader Imports and Worker**

We need to import QComboBox and create a new worker for camera detection.

**Instruction:** In src/reader.py, append QComboBox to the existing PySide6.QtWidgets import (do not reorder existing imports).

**Instruction:** In src/reader.py, insert the following class **after** the CameraWorker class (around line 95):

class CameraDetectorWorker(SafeRunnable):
    """
    Worker thread to synchronously probe for available camera indices.
    """

    def \_\_init\_\_(self):
        super().\_\_init\_\_()
        self.signals \= BaseWorkerSignals()
        self.result \= Signal(list)

    def work(self):
        """
        Probes indices 0 up to MAX\_CAMERA\_INDEX\_CHECK for available devices.
        Returns a list of (display\_name, index) for available cameras.
        """
        available\_cameras \= \[\]
        max\_index \= config.MAX\_CAMERA\_INDEX\_CHECK

        \# We intentionally try CAP\_DSHOW first for Windows stability,
        \# but keep it general for others as a fallback.
        preferred\_api \= cv2.CAP\_DSHOW

        for i in range(max\_index):
            \# Try with the preferred API first, then default
            cap \= cv2.VideoCapture(i, preferred\_api)
            if not cap.isOpened():
                cap.release()
                \# Try again with default backend if preferred failed
                cap \= cv2.VideoCapture(i)

            if cap.isOpened():
                \# Note: OpenCV doesn't give a friendly name, so we construct one.
                name \= f"Camera {i}"
                if i \== config.DEFAULT\_CAMERA\_INDEX:
                    name \+= " (Default / Built-in)"

                available\_cameras.append((name, i))
                cap.release()
            else:
                cap.release()

        self.result.emit(available\_cameras)

### **Step 3: Update ReaderTab UI and Initialization**

We need to add the combo box to the UI and handle the detection logic.

**Instruction:** In src/reader.py, replace the \_\_init\_\_ method of ReaderTab with:

    def \_\_init\_\_(self):
        super().\_\_init\_\_()
        self.threadpool \= QThreadPool()
        self.camera\_worker \= None
        self.available\_cameras \= \[\]  \# Stores (display\_name, index)
        self.init\_ui()
        self.start\_camera\_detection()

**Instruction:** In src/reader.py, replace the init\_ui method of ReaderTab with:

    def init\_ui(self):
        """Setup the user interface layout."""
        main\_layout \= QHBoxLayout(self)

        \# \--- Left Column: Camera Feed \---
        feed\_panel \= QGroupBox("Camera Feed")
        feed\_layout \= QVBoxLayout(feed\_panel)

        self.lbl\_feed \= QLabel("Camera Off")
        self.lbl\_feed.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl\_feed.setStyleSheet(
            f"background-color: {config.QR\_COLOR\_DARK}; "
            f"color: {config.QR\_COLOR\_LIGHT}; "
            f"border: 1px solid {config.PALETTE\_CONTAINER};"
        )
        self.lbl\_feed.setMinimumSize(400, 300\)
        \# Set a scaling policy to allow resizing but keep aspect ratio
        self.lbl\_feed.setScaledContents(True)

        feed\_layout.addWidget(self.lbl\_feed)

        \# Controls under the feed
        controls\_layout \= QHBoxLayout()

        \# Camera Selection Dropdown
        self.camera\_combo \= QComboBox()
        self.camera\_combo.setToolTip("Select the camera device to use.")
        self.camera\_combo.addItem("Searching for cameras...")
        self.camera\_combo.setEnabled(False)
        controls\_layout.addWidget(self.camera\_combo)

        self.btn\_start \= QPushButton("Start Camera")
        self.btn\_start.clicked.connect(self.start\_camera)
        self.btn\_start.setEnabled(False)  \# Disabled until camera list found

        self.btn\_stop \= QPushButton("Stop Camera")
        self.btn\_stop.clicked.connect(self.stop\_camera)
        self.btn\_stop.setEnabled(False)

        controls\_layout.addWidget(self.btn\_start)
        controls\_layout.addWidget(self.btn\_stop)
        feed\_layout.addLayout(controls\_layout)

        main\_layout.addWidget(feed\_panel, stretch=2)

        \# \--- Right Column: Results \---
        result\_panel \= QGroupBox("Detected Content")
        result\_layout \= QVBoxLayout(result\_panel)

        self.txt\_result \= QTextEdit()
        self.txt\_result.setReadOnly(True)
        self.txt\_result.setPlaceholderText("Scan a QR code to see content here...")
        result\_layout.addWidget(self.txt\_result)

        self.btn\_copy \= QPushButton("Copy to Clipboard")
        self.btn\_copy.clicked.connect(self.copy\_to\_clipboard)
        self.btn\_copy.setEnabled(False)
        result\_layout.addWidget(self.btn\_copy)

        main\_layout.addWidget(result\_panel, stretch=1)

**Instruction:** In src/reader.py, insert the following detection methods into ReaderTab (after init\_ui):

    def start\_camera\_detection(self):
        """Starts the asynchronous worker to find available camera devices."""
        detector \= CameraDetectorWorker()
        detector.result.connect(self.handle\_camera\_detection)
        detector.signals.error.connect(self.handle\_error)
        self.threadpool.start(detector)

    @Slot(list)
    def handle\_camera\_detection(self, camera\_list: list):
        """Populates the camera selection dropdown with detected cameras."""
        self.available\_cameras \= camera\_list
        self.camera\_combo.clear()
        self.camera\_combo.setEnabled(False)

        if not camera\_list:
            self.camera\_combo.addItem("No cameras found")
            self.lbl\_feed.setText("No cameras detected.")
            return

        \# Populate combo box with name (as text) and index (as data)
        for name, index in camera\_list:
            self.camera\_combo.addItem(name, userData=index)

        \# Select the first detected camera and enable controls
        self.camera\_combo.setCurrentIndex(0)
        self.camera\_combo.setEnabled(True)
        self.btn\_start.setEnabled(True)
        self.lbl\_feed.setText("Ready to start camera.")

**Instruction:** In src/reader.py, replace the start\_camera method in ReaderTab with:

    @Slot()
    def start\_camera(self):
        """Starts the camera worker."""
        if self.camera\_worker is not None or not self.available\_cameras:
            return

        \# Get the selected camera index from the combo box data
        selected\_index \= self.camera\_combo.currentData()
        if selected\_index is None:
            QMessageBox.warning(self, "Camera Error", "No camera selected or available.")
            return

        self.camera\_worker \= CameraWorker(camera\_index=selected\_index)
        self.camera\_worker.signals.frame\_captured.connect(self.update\_feed)
        self.camera\_worker.signals.code\_detected.connect(self.handle\_detection)
        self.camera\_worker.signals.error.connect(self.handle\_error)
        self.camera\_worker.signals.finished.connect(self.on\_camera\_stopped)

        self.threadpool.start(self.camera\_worker)

        self.btn\_start.setEnabled(False)
        self.btn\_stop.setEnabled(True)
        self.camera\_combo.setEnabled(False)
        self.lbl\_feed.setText(
            f"Starting {self.camera\_combo.currentText()}..."
        )

**Instruction:** In src/reader.py, replace the on\_camera\_stopped method in ReaderTab with:

    @Slot()
    def on\_camera\_stopped(self):
        """Resets UI when camera stops."""
        self.btn\_start.setEnabled(True)
        self.btn\_stop.setEnabled(False)
        if self.available\_cameras:
            self.camera\_combo.setEnabled(True)
        self.lbl\_feed.clear()
        self.lbl\_feed.setText("Camera Off")

### **Step 4: Update Tests**

We must verify the new worker and the UI state transitions.

**Instruction:** In tests/unit/test\_reader.py, update the imports to include CameraDetectorWorker.

**Instruction:** In tests/unit/test\_reader.py, insert the following test **after** test\_camera\_worker\_exception\_handling:

@patch("src.reader.config.MAX\_CAMERA\_INDEX\_CHECK", 5\)
def test\_camera\_detector\_worker(qtbot, mock\_cv2):
    """
    Test that CameraDetectorWorker correctly probes indices and reports available cameras.
    Simulates cameras at indices 0 and 2\.
    """
    \# Mock cv2.VideoCapture to simulate which indices successfully open
    mock\_caps \= {}
    mock\_cv2.CAP\_DSHOW \= 700  \# Mock backend flag

    def mock\_video\_capture(index, api=None):
        mock\_cap \= MagicMock()

        \# Simulate successful open for indices 0 and 2
        if index \== 0:
            mock\_cap.isOpened.return\_value \= True
        elif index \== 2:
            mock\_cap.isOpened.return\_value \= True
        else:
            mock\_cap.isOpened.return\_value \= False

        mock\_caps\[index\] \= mock\_cap
        return mock\_cap

    mock\_cv2.VideoCapture.side\_effect \= mock\_video\_capture

    worker \= CameraDetectorWorker()

    with qtbot.waitSignal(worker.result, timeout=2000) as blocker:
        worker.run()

    \# The result signal emits a list of (name, index) tuples
    camera\_list \= blocker.args\[0\]

    expected\_cameras \= \[
        ("Camera 0 (Default / Built-in)", 0),
        ("Camera 2", 2),
    \]

    assert len(camera\_list) \== 2
    assert camera\_list \== expected\_cameras

    \# Verify that mock objects were released
    assert mock\_caps\[0\].release.called
    assert mock\_caps\[2\].release.called

**Instruction:** In tests/unit/test\_reader.py, replace test\_reader\_tab\_ui\_initialization with:

def test\_reader\_tab\_ui\_initialization(qtbot):
    """
    Verify ReaderTab UI elements are initialized correctly.
    """
    \# Patch ThreadPool to prevent accidental execution if logic leaks
    with patch("PySide6.QtCore.QThreadPool.start"):
        widget \= ReaderTab()
        qtbot.addWidget(widget)

        assert widget.lbl\_feed.text() \== "Camera Off"
        \# Start button is disabled initially, waiting for detection
        assert widget.btn\_start.isEnabled() is False
        assert widget.btn\_stop.isEnabled() is False
        assert widget.camera\_worker is None
        \# Combo box is present but showing initial text and disabled
        assert widget.camera\_combo.currentText() \== "Searching for cameras..."
        assert widget.camera\_combo.isEnabled() is False

**Instruction:** In tests/unit/test\_reader.py, replace test\_reader\_tab\_start\_stop\_logic with:

def mock\_detector\_worker\_start(widget):
    """Mocks the camera detection result needed for UI tests."""
    camera\_list \= \[
        ("Camera 0 (Built-in)", 0),
        ("External Camera", 1),
    \]
    widget.handle\_camera\_detection(camera\_list)

@patch.object(ReaderTab, "start\_camera\_detection", side\_effect=mock\_detector\_worker\_start)
def test\_reader\_tab\_start\_stop\_logic(mock\_start\_detection, qtbot, mock\_cv2):
    """
    Test the interaction between UI buttons and the worker lifecycle with camera selection.
    """
    widget \= ReaderTab()
    qtbot.addWidget(widget)

    \# After mocking, the detection is simulated to run synchronously via handle\_camera\_detection
    mock\_start\_detection.assert\_called\_once()

    \# 1\. Verify initial state after detection is mocked to be complete
    assert widget.camera\_combo.count() \== 2
    assert widget.camera\_combo.currentText() \== "Camera 0 (Built-in)"
    assert widget.camera\_combo.currentData() \== 0
    assert widget.camera\_combo.isEnabled() is True
    assert widget.btn\_start.isEnabled() is True
    assert widget.btn\_stop.isEnabled() is False

    \# Mock the QThreadPool.start method to avoid threading issues
    with patch.object(widget.threadpool, "start") as mock\_thread\_start:
        \# 2\. Click Start (select Camera 1 / index 1\)
        widget.camera\_combo.setCurrentIndex(1)
        qtbot.mouseClick(widget.btn\_start, Qt.MouseButton.LeftButton)

        \# Assertions after start
        mock\_thread\_start.assert\_called\_once()
        \# Verify CameraWorker was instantiated with the selected index
        assert widget.camera\_worker.camera\_index \== 1
        assert widget.btn\_start.isEnabled() is False
        assert widget.btn\_stop.isEnabled() is True
        assert widget.camera\_combo.isEnabled() is False
        assert "Starting External Camera..." in widget.lbl\_feed.text()

        \# 3\. Click Stop
        \# Manually trigger the finished flow since thread is mocked
        widget.on\_camera\_stopped()

        \# Assertions after stop
        assert widget.btn\_start.isEnabled() is True
        assert widget.btn\_stop.isEnabled() is False
        assert widget.camera\_combo.isEnabled() is True \# Re-enabled
        assert widget.lbl\_feed.text() \== "Camera Off"
