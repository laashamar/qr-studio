# migrate_camera_imports.ps1
#
# Script to update all imports from camera_backend to src/camera/stream

### 📌 The right time to run the migration script
# 1. **After you've moved the code**
# When `CameraStream` has been moved from `src/camera_backend.py` to #`src/camera/stream.py` and you've created the new modules #(`reconnection.py`, `watchdog.py`, `fps_monitor.py`).

# 2. **Before deleting the old file**
# Leave `camera_backend.py` still in the repo when you run the script, # so you can compare and verify that all imports are up to date.

# 👉 In short: **run the script right after you've moved the code, but before # you delete the old file, and always follow up with a full test run.**



# migrate_camera_imports.ps1
# Script to update all imports from camera_backend to src/camera/stream

# Root of your project (adjust if needed)
$ProjectRoot = "C:\Users\laash\QR_Studio"

# Find all Python files under the project root
$files = Get-ChildItem -Path $ProjectRoot -Recurse -Include *.py

foreach ($file in $files) {
    (Get-Content $file.FullName) |
        ForEach-Object {
            $_ -replace 'from src\.camera_backend import CameraStream', 'from src.camera.stream import CameraStream' `
               -replace 'import src\.camera_backend', 'import src.camera.stream' `
               -replace 'camera_backend\.CameraStream', 'stream.CameraStream'
        } | Set-Content $file.FullName
}

Write-Host "✅ Migration complete. All camera_backend imports updated to src.camera.stream."
