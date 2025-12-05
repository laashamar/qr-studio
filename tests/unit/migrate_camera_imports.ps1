# migrate_camera_imports.ps1
#
# Automatisk refaktorering av kameramodul-importer.
# Genererer en detaljert rapportfil med tidsstempel.

# 1. Konfigurasjon og Oppsett
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectRoot = $ScriptDir
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$ReportFile = Join-Path $ScriptDir "migration_report_$Timestamp.txt"

# Funksjon for å logge til både konsoll og fil
function Log-Message {
    param (
        [string]$Message,
        [string]$Level = "INFO" # INFO, CHANGE, WARNING
    )
    $Time = Get-Date -Format "HH:mm:ss"
    $LogLine = "[$Time] [$Level] $Message"

    # Skriv til fil
    Add-Content -Path $ReportFile -Value $LogLine

    # Skriv til konsoll med farger
    switch ($Level) {
        "CHANGE" { Write-Host $LogLine -ForegroundColor Green }
        "WARNING" { Write-Host $LogLine -ForegroundColor Yellow }
        default { Write-Host $LogLine }
    }
}

# Start rapport
Log-Message "STARTER MIGRERINGSRAPPORT"
Log-Message "Prosjektrot: $ProjectRoot"
Log-Message "Rapportfil: $ReportFile"
Log-Message "---------------------------------------------------"

# 2. Finn alle Python-filer
$files = Get-ChildItem -Path $ProjectRoot -Recurse -Include *.py

$filesChecked = 0
$filesChanged = 0

foreach ($file in $files) {
    $filesChecked++
    $filePath = $file.FullName
    $relativePath = $file.FullName.Replace($ProjectRoot, "")

    # Les innhold
    $content = Get-Content $filePath
    $newContent = @()
    $fileWasModified = $false

    # 3. Prosesser linje for linje for å logge nøyaktige endringer
    foreach ($line in $content) {
        $newLine = $line

        # Sjekk 1: 'from src.camera_backend import CameraStream'
        if ($line -match 'from src\.camera_backend import CameraStream') {
            $newLine = $line -replace 'from src\.camera_backend import CameraStream', 'from src.camera.stream import CameraStream'
            Log-Message "Endrer i $relativePath" "CHANGE"
            Log-Message "  - FØR:   $line"
            Log-Message "  + ETTER: $newLine"
            $fileWasModified = $true
        }
        # Sjekk 2: 'import src.camera_backend'
        elseif ($line -match 'import src\.camera_backend') {
            $newLine = $line -replace 'import src\.camera_backend', 'import src.camera.stream'
            Log-Message "Endrer i $relativePath" "CHANGE"
            Log-Message "  - FØR:   $line"
            Log-Message "  + ETTER: $newLine"
            $fileWasModified = $true
        }
        # Sjekk 3: 'camera_backend.CameraStream' referanser
        elseif ($line -match 'camera_backend\.CameraStream') {
            $newLine = $line -replace 'camera_backend\.CameraStream', 'stream.CameraStream'
            Log-Message "Endrer i $relativePath" "CHANGE"
            Log-Message "  - FØR:   $line"
            Log-Message "  + ETTER: $newLine"
            $fileWasModified = $true
        }

        $newContent += $newLine
    }

    # 4. Lagre filen hvis endringer ble funnet
    if ($fileWasModified) {
        $newContent | Set-Content $filePath
        $filesChanged++
    }
}

# 5. Oppsummering
Log-Message "---------------------------------------------------"
Log-Message "MIGRERING FULLFØRT"
Log-Message "Filer sjekket: $filesChecked"
Log-Message "Filer endret:  $filesChanged"
Log-Message "Detaljert rapport er lagret i: $ReportFile"

# Åpne rapportfilen automatisk (valgfritt, fjern hvis uønsket)
# Invoke-Item $ReportFile
