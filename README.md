# **QR Studio**

**A modern, hybrid utility for generating and scanning QR codes.**

**QR Studio** is a sophisticated desktop application built on **Python 3.12** and the **PySide6** (Qt) framework. It serves as a comprehensive hub for QR code interaction, eliminating the need for unreliable web-based tools by providing a secure, local, and high-precision solution.

## **🌟 Key Features**

### **1\. The Generator (High Fidelity)**

Powered by the **Segno** library, the generator module prioritizes mathematical precision.

* **Vector Output:** Generates scalable SVG files perfect for professional print and high-DPI displays.  
* **Customization:** Granular control over error correction levels (L, M, Q, H), colors, and borders.  
* **Versatile Inputs:** Supports plain text, URLs, Wi-Fi credentials, and vCard data.

### **2\. The Reader (Real-Time Computer Vision)**

The scanning module leverages **OpenCV** to transform standard webcams into responsive barcode scanners.

* **Non-Blocking UI:** Utilizes a multi-threaded architecture (QThread) to process video streams without freezing the interface.  
* **Visual Feedback:** Detects QR codes in real-time and renders bounding boxes directly on the video feed.  
* **Hybrid Input:** Supports scanning from live video or static image files.

## **🛠️ Technology Stack**

* **Core:** Python 3.12  
* **GUI:** PySide6 (Qt for Python)  
* **QR Generation:** Segno (Modern, pure-Python, SVG support)  
* **Computer Vision:** OpenCV (opencv-python)  
* **Dependency Management:** Poetry  
* **Quality Assurance:** Pytest, Ruff, Black

## **🚀 Installation & Setup**

This project uses **Poetry** for dependency management to ensure a reproducible environment.

### **Prerequisites**

* Python 3.12 or higher.  
* Poetry installed (pip install poetry).

### **Steps**

1. **Clone the repository:**  
   git clone \[https://github.com/yourusername/qr-studio.git\](https://github.com/yourusername/qr-studio.git)  
   cd qr-studio

2. **Install dependencies:**  
   poetry install

3. **Run the application:**  
   poetry run python src/main.py

## **🧪 Development Workflow**

We enforce strict code quality standards. Ensure you run the test suite and linters before committing changes.

### **Running Tests**

Execute the test suite with coverage report (target: \>80% coverage):

poetry run pytest

### **Code Formatting & Linting**

The project uses **Ruff** for linting and **Black** for formatting.

\# Format code  
poetry run black .

\# Lint code  
poetry run ruff check .

## **📂 Project Structure**

qr-studio/  
├── src/  
│   ├── \_\_init\_\_.py  
│   ├── main.py          \# Application entry point (Bootstrapping)  
│   ├── window.py        \# Main GUI definition and layout  
│   └── ...              \# Core logic modules (Generator/Reader)  
├── tests/  
│   ├── \_\_init\_\_.py  
│   └── test\_sanity.py   \# Basic environment and GUI tests  
├── pyproject.toml       \# Poetry configuration and dependency lock  
└── README.md            \# Project documentation

## **📄 License**

This project is licensed under the MIT License \- see the [LICENSE](https://www.google.com/search?q=LICENSE) file for details.