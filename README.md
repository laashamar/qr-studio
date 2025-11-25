# **QR Studio**

**A modern, hybrid utility for generating and scanning QR codes.**

**QR Studio** is a sophisticated desktop application built on **Python 3.12** and the **PySide6** (Qt) framework. It serves as a comprehensive hub for QR code interaction, eliminating the need for unreliable web-based tools by providing a secure, local, and high-precision solution.

## **🌟 Key Features**

### **1\. The Generator (High Fidelity & Async)**

Powered by the **Segno** library, the generator module prioritizes mathematical precision and responsiveness.

* **Asynchronous Architecture:** Uses QThreadPool and QRunnable to ensure the UI never freezes during generation or file saving.
* **Vector Output:** Generates scalable SVG files perfect for professional print and high-DPI displays.
* **Customization:** Granular control over error correction levels (L, M, Q, H), colors, and borders.
* **Versatile Inputs:** Supports plain text, URLs, Wi-Fi credentials, and vCard data.

### **2\. The Reader (Real-Time Computer Vision)**

The scanning module leverages **OpenCV** to transform standard webcams into responsive barcode scanners.

* **Non-Blocking UI:** Utilizes a multi-threaded architecture to process video streams.
* **Visual Feedback:** Detects QR codes in real-time and renders bounding boxes directly on the video feed.
* **Hybrid Input:** Supports scanning from live video or static image files.

## **🛠️ Technology Stack**

* **Core:** Python 3.12
* **GUI:** PySide6 (Qt for Python)
* **QR Generation:** Segno (Modern, pure-Python, SVG support)
* **Computer Vision:** OpenCV (opencv-python)
* **Dependency Management:** Poetry
* **Quality Assurance:** Pytest, Ruff, Black, Pre-commit

## **🚀 Installation & Setup**

This project uses **Poetry** for dependency management to ensure a reproducible environment.

### **Prerequisites**

* Python 3.12 or higher.
* Poetry installed (pip install poetry).

### **Steps**

1. **Clone the repository:**
   git clone \[<https://github.com/laashamar/qr-studio.git\>](<https://github.com/laashamar/qr-studio.git>)
   cd qr-studio

2. **Install dependencies (including dev tools):**
   poetry install

3. Install Git Hooks (Pre-commit):
   This ensures code quality checks run automatically before every commit.
   poetry run pre-commit install

4. **Run the application:**
   poetry run python src/main.py

## **🧪 Development Workflow**

We enforce strict code quality standards. The CI pipeline will fail if these standards are not met.

### **Automated Checks (Pre-commit)**

Linting and formatting happen automatically when you commit. To run them manually:

poetry run pre-commit run \--all-files

### **Running Tests**

The test suite is configured to automatically generate HTML reports, rotate old logs, and open the latest report in your browser.

**Run All Tests (with coverage & auto-report):**

poetry run pytest

Reports are stored in %LOCALAPPDATA%/QR-Studio.

**Run Specific Layers:**

poetry run pytest tests/unit
poetry run pytest tests/integration

## **📂 Project Structure**

qr-studio/
├── .github/
│   └── workflows/          \# CI/CD pipelines (GitHub Actions)
├── src/
│   ├── \_\_init\_\_.py
│   ├── main.py             \# Application entry point (Bootstrapping)
│   ├── window.py           \# Main GUI definition and layout
│   ├── generator.py        \# QR Generation UI (View)
│   ├── workers.py          \# Async Logic & I/O (Controller/Model)
│   ├── reader.py           \# QR Reader UI & Camera Logic
│   └── config.py           \# Configuration Constants
├── tests/
│   ├── conftest.py         \# Pytest hooks (Report rotation/Auto-open)
│   ├── unit/               \# Isolated unit tests
│   ├── integration/        \# Component integration tests
│   └── e2e/                \# End-to-End / System tests
├── .pre-commit-config.yaml \# Git hooks configuration
├── pyproject.toml          \# Poetry configuration and dependency lock
└── README.md               \# Project documentation

## **📄 License**

This project is licensed under the MIT License \- see the [LICENSE.md](http://docs.google.com/LICENSE.md) file for details.
