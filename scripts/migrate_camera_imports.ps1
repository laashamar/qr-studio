# migrate_camera_imports.ps1 (archived)
# Script to update all imports from camera_backend to src/camera/stream
# Archived after Phase 1 migration.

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
