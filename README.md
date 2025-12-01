# **QR Studio**

**A modern, hybrid utility for generating and scanning QR codes.**

**QR Studio** is a sophisticated desktop application built on **Python 3.12** and the **PySide6** (Qt) framework. It serves as a comprehensive hub for QR code interaction, eliminating the need for unreliable web-based tools by providing a secure, local, and high-precision solution.

## **🌟 Key Features**

### **1. The Generator (High Fidelity & Async)**

Powered by the **Segno** library, the generator module prioritizes mathematical precision and responsiveness.

* **Asynchronous Architecture:** Uses `QThreadPool` and `QRunnable` to ensure the UI never freezes during generation or file saving.
* **Vector Output:** Generates scalable SVG files perfect for professional print and high-DPI displays.
* **Customization:** Granular control over error correction levels (L, M, Q, H), colors, and borders.
* **Versatile Inputs:** Supports plain text, URLs, Wi-Fi credentials, vCard data, Email, Phone, and SMS.

### **2. The Reader (Real-Time Computer Vision)**

The scanning module leverages **OpenCV** to transform standard webcams into responsive barcode scanners.

* **Non-Blocking UI:** Utilizes a multi-threaded architecture (`CameraWorker`) to process video streams without UI lockups.
* **Visual Feedback:** Detects QR codes in real-time and renders bounding boxes directly on the video feed via the `vision` module.
* **Privacy-First:** Processes video feeds locally; no data is sent to the cloud.

### **3. The Image Reader (Static Analysis)**

A dedicated tool for decoding QR codes from image files.

*   **File Support:** Loads PNG, JPG, JPEG, and BMP formats.
*   **Static Analysis:** Uses the same robust OpenCV detection engine as the live reader.
*   **Simple Workflow:** Open an image, view the preview, and copy the decoded content.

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
* Poetry installed (`pip install poetry`).

### **Steps**

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/laashamar/qr-studio.git](https://github.com/laashamar/qr-studio.git)
   cd qr-studio
