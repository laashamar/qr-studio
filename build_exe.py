# build_exe.py

import importlib.util
import subprocess
import sys
from pathlib import Path


def build_exe():
    """
    Builds the QR-Studio executable using PyInstaller.
    """
    # 1. Define paths
    project_root = Path.cwd()
    entry_point = project_root / "src" / "main.py"
    icon_path = project_root / ".resources" / "QR-Studio256_transparent.ico"
    resources_path = project_root / ".resources"

    output_name = "QR-Studio"

    # Verify paths
    if not entry_point.exists():
        print(f"Error: Entry point not found at {entry_point}")
        sys.exit(1)

    if not icon_path.exists():
        print(f"Warning: Icon not found at {icon_path}. Building without icon.")
        icon_arg = []
    else:
        icon_arg = [f"--icon={icon_path}"]

    # Check for .premium package
    premium_path = project_root / ".premium"
    premium_arg = []
    if premium_path.exists():
        print("Stats: Premium package found. Including in build.")
        # Include as data directory so dynamic import continues to work
        # Destination is .premium at root of bundle
        sep = ";" if sys.platform == "win32" else ":"
        premium_arg = [f"--add-data={premium_path}{sep}.premium"]
    else:
        print("Stats: Premium package NOT found. Building standard version.")

    # 2. Construct PyInstaller arguments
    args = (
        [
            "pyinstaller",
            "--noconfirm",
            "--clean",
            "--windowed",  # No console window
            f"--name={output_name}",
            # Include the .resources directory
            f"--add-data={resources_path}"
            f"{';' if sys.platform == 'win32' else ':'}.resources",
            # Optimize imports
            "--collect-submodules=segno",
            "--collect-submodules=phonenumbers",
            "--hidden-import=src",
            # Paths
            f"--paths={project_root}",
        ]
        + icon_arg
        + premium_arg
        + [str(entry_point)]
    )

    print("--- Starting Build Process ---")
    print(f"Command: {' '.join(args)}")

    # 3. Run PyInstaller
    try:
        subprocess.check_call(args)
        print("\n" + "=" * 40)
        exe_path = project_root / "dist" / output_name / (output_name + ".exe")
        print(f"✅ Build Success! Executable located at:\n{exe_path}")
        print("=" * 40)
    except subprocess.CalledProcessError as e:
        print(f"❌ Build Failed with error code {e.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    # Ensure dependencies are installed
    if importlib.util.find_spec("PyInstaller") is None:
        print("Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])

    build_exe()
