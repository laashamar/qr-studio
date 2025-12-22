# QR Studio

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Qt](https://img.shields.io/badge/Qt-PySide6-green.svg)](https://doc.qt.io/qtforpython/)
[![Tests](https://img.shields.io/badge/tests-230_passed-brightgreen.svg)](tests/)
[![Coverage](https://img.shields.io/badge/coverage-95%25-brightgreen.svg)](tests/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE.md)

> **A professional desktop application for QR code generation and scanning with real-time computer vision.**

QR Studio is a privacy-focused, feature-rich desktop application that eliminates the need for unreliable web-based QR code tools. Built with Python 3.12 and PySide6 (Qt), it provides blazingly fast QR code generation, real-time camera scanning, and static image analysis—all running locally on your machine.

## 📥 Download & Installation

For end-users, we provide pre-compiled binaries that **do not require Python** to be installed.

### Option 1: Installer (Recommended)

1. Download `QRStudio_Setup_v1.0.exe` from the [Releases](https://github.com/laashamar/qr-studio/releases/tag/v1.0.0) page.
2. Run the installer and follow the on-screen instructions.
3. Launch **QR Studio** from your Start Menu or Desktop shortcut.

### Option 2: Portable Version

1. Download `QR-Studio.exe` from the [Releases](https://github.com/laashamar/qr-studio/releases/tag/v1.0.0) page.
2. Place the file anywhere on your computer (e.g., Desktop or a USB drive).
3. Double-click `QR-Studio.exe` to run it instantly.

## ✨ Features

![QR Studio Features](.resources/features_stack.png)

### 🎨 **QR Code Generator**

- **Professional Output**: Generate vector SVG files for print-ready quality, plus PNG format
- **Rich Content Types**: Text, URLs, Wi-Fi credentials, vCard contacts, Email, Phone numbers, and SMS
- **Asynchronous Processing**: Non-blocking UI with worker threads ensures smooth operation even with large QR codes
- **Full Customization**: Adjustable error correction levels (L/M/Q/H), scale, border size, and colors
- **Live Preview**: Real-time preview updates as you type or adjust settings

### 📷 **Real-Time Camera Scanner**

- **Computer Vision Powered**: Uses OpenCV for robust QR code detection from any webcam
- **Visual Feedback**: Live bounding box overlay shows detected codes in real-time
- **Multi-Camera Support**: Automatic detection and switching between multiple cameras
- **Smart Recovery**: Automatic camera reconnection and diagnostic tools for troubleshooting
- **Privacy First**: All processing happens locally—no data leaves your machine

### 🖼️ **Image File Scanner**

- **Batch Processing Ready**: Decode QR codes from existing image files (PNG, JPG, JPEG, BMP)
- **Visual Preview**: See the source image alongside decoded content
- **One-Click Copy**: Instantly copy decoded content to clipboard

### 🏗️ **Architecture & Quality**

- **Clean Architecture**: Separation of concerns with dedicated modules for UI, logic, and vision
- **Thread-Safe**: Worker pattern with `QThreadPool` prevents UI freezing
- **Memory Safe**: Comprehensive memory leak tests verify proper resource cleanup
- **Well Tested**: 230 unit and integration tests with 95% code coverage
- **Type Hints**: Full type annotation for better IDE support and fewer bugs
- **Documented**: Extensive inline documentation and architecture notes

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Language** | Python 3.12 | Modern Python features, type hints, performance |
| **GUI Framework** | PySide6 (Qt 6.10) | Native cross-platform desktop UI |
| **QR Generation** | Segno 1.6 | Pure Python, SVG support, Micro QR codes |
| **Computer Vision** | OpenCV 4.12 | Real-time video processing and QR detection |
| **Validation** | phonenumbers 9.0 | International phone number validation |
| **HTML Parsing** | BeautifulSoup4 4.14 + lxml 6.0 | Report generation and injection |
| **Build Tool** | Poetry | Deterministic dependency management |
| **Testing** | pytest 9.0 + pytest-qt 4.5 | Comprehensive test suite |
| **Code Quality** | Black 25.11 + Ruff 0.14 | Formatting and linting |
| **Pre-commit** | pre-commit 4.5 | Automated quality checks |

## 🚀 Development Quick Start

### Prerequisites

- **Python 3.12 or higher** ([Download](https://www.python.org/downloads/))
- **Poetry** for dependency management:

  ```bash
  pip install poetry
  ```

### Installation

1. **Clone the repository:**

   ```bash
   git clone https://github.com/laashamar/qr-studio.git
   cd qr-studio
   ```

2. **Install dependencies:**

   ```bash
   poetry install
   ```

3. **Run the application:**

   ```bash
   poetry run python -m src.main
   ```

### First Launch

On first launch, QR Studio will guide you through a quick setup wizard to configure:

- Default country code for phone number validation
- Regional preferences for vCard generation

## 📖 Usage

### Generating QR Codes

1. Select the **Generator** tab
2. Choose your content type (Text/URL, Wi-Fi, vCard, etc.)
3. Enter your content or fill in the dialog form
4. Adjust settings (error correction, scale, border)
5. Preview updates in real-time
6. Select your format (PNG/SVG) from the dropdown
7. Click **Save QR Code**

**Pro tip**: Use SVG format for logos and print materials—it scales infinitely without quality loss.

### Scanning with Camera

1. Select the **Reader** tab
2. Click **Start Camera** (first run will detect available cameras)
3. Point your camera at a QR code
4. Detected content appears instantly with visual feedback
5. Click **Copy to Clipboard** to use the content

**Troubleshooting**: If a camera fails, use **Run Diagnostics** to detect working alternatives.

### Scanning from Images

1. Select the **Image Reader** tab
2. Click **Open Image** and select a file
3. View the decoded content immediately
4. Click **Copy to Clipboard** to use the content

## 🧪 Development

### Running Tests

Run the full test suite:

```bash
poetry run pytest
```

Run with coverage report:

```bash
poetry run pytest --cov=src --cov-report=html
```

Run specific test categories:

```bash
# Unit tests only
poetry run pytest tests/unit/

# Integration tests only
poetry run pytest tests/integration/

# Memory leak tests
poetry run pytest tests/unit/test_memory_leaks.py
```

### Code Quality

Format code with Black:

```bash
poetry run black src/ tests/
```

Lint with Ruff:

```bash
poetry run ruff check src/ tests/
```

Run pre-commit hooks:

```bash
poetry run pre-commit run --all-files
```

### Project Structure

```text
qr-studio/
├── src/
│   ├── main.py              # Application entry point
│   ├── window.py            # Main window and tab management
│   ├── generator.py         # QR code generation UI
│   ├── reader_tab.py        # Reader tab UI coordination
│   ├── image_reader.py      # Static image scanner UI
│   ├── workers.py           # Background worker threads
│   ├── content_builder.py   # Content builders registry
│   ├── camera/              # Camera subsystem (SRP-compliant)
│   │   ├── detector.py      # Device enumeration worker
│   │   ├── worker.py        # Frame capture and QR detection
│   │   ├── diagnostics.py   # Error UI widget
│   │   ├── stream.py        # CameraStream orchestration
│   │   ├── reconnection.py  # Reconnector (retry policy)
│   │   ├── watchdog.py      # Watchdog (stall detection)
│   │   └── fps_monitor.py   # FPS monitoring/logging
│   ├── vision.py            # Computer vision utilities
│   ├── dialogs.py           # Input dialogs for complex content
│   ├── core.py              # Base classes and utilities
│   ├── config.py            # Configuration constants
│   ├── settings.py          # Persistent settings management
│   ├── styles.py            # UI styling constants
│   ├── logging_service.py   # Structured logging
│   └── reporting.py         # HTML test report generation
├── tests/
│   ├── unit/                # Unit tests (92% coverage)
│   ├── integration/         # Integration tests
│   ├── conftest.py          # Pytest configuration
│   └── README.md            # Testing documentation
├── pyproject.toml           # Project configuration
├── LICENSE.md               # MIT License
└── README.md                # This file
```

## 🧵 Architecture Highlights

### Threaded Worker Pattern

QR Studio uses Qt's `QThreadPool` and custom `SafeRunnable` workers to ensure:

- UI remains responsive during CPU-intensive operations
- Camera I/O doesn't block the event loop
- Proper error handling with signal-based communication

### Memory Safety

Comprehensive memory leak tests verify:

- QPixmap/QImage objects are properly released
- Worker threads clean up after completion
- Camera streams release resources on stop
- Widgets are garbage collected when deleted

### Hardware Mocking

All hardware-dependent code (cameras, file dialogs, clipboard) is fully mockable for:

- Headless CI/CD execution
- Deterministic test results
- Fast test execution (111 tests in ~20 seconds)

## 📊 Test Coverage

Current coverage: **95%** (exceeds 95% threshold)

| Module | Coverage | Notes |
|--------|----------|-------|
| `core.py`, `config.py`, `styles.py`, `vision.py` | 100% | Core infrastructure |
| `camera/` (detector, worker, diagnostics, etc.) | 100% | Camera subsystem |
| `content_builder.py` | 100% | Strategy pattern for QR content |
| `dialogs.py`, `validators.py`, `logging_service.py` | 98% | UI components & Utilities |
| `settings.py` | 97% | Configuration persistence |
| `reporting.py` | 99% | HTML Reporting |
| `generator.py` | 92% | Complex UI generation logic |
| `reader_tab.py`, `stream.py`, `workers.py` | 92% | Threaded orchestration |

See [`tests/README.md`](tests/README.md) for detailed testing documentation.

## 🤝 Contributing

Contributions are welcome! Please ensure:

1. All tests pass: `poetry run pytest`
2. Coverage remains above 85%: `poetry run pytest --cov=src`
3. Code is formatted: `poetry run black src/ tests/`
4. Linting passes: `poetry run ruff check src/ tests/`
5. Pre-commit hooks pass: `poetry run pre-commit run --all-files`

See [`tests/README.md`](tests/README.md) for testing best practices and mocking strategies.

## 📝 License

This project is licensed under the MIT License - see the [LICENSE.md](LICENSE.md) file for details.

## 🙏 Acknowledgments

- **Segno** - Pure Python QR code generator with excellent API
- **OpenCV** - Robust computer vision library
- **Qt/PySide6** - Professional cross-platform UI framework
- **pytest** - Powerful testing framework

## 📧 Contact

**Loke Aashamar** - [@laashamar](https://github.com/laashamar)

Project Link: [https://github.com/laashamar/qr-studio](https://github.com/laashamar/qr-studio)

---

<!-- markdownlint-disable MD033 MD036 -->
<div align="center">

*Made with ❤️ using Python and Qt*

</div>
<!-- markdownlint-enable MD033 MD036 -->
