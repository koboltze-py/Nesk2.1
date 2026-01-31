# Nesk2 Build Script
# Erstellt eine standalone EXE-Datei

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Nesk2 EXE Builder" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Prüfe PyInstaller
Write-Host "[1/5] Prüfe PyInstaller..." -ForegroundColor Yellow
try {
    $pyinstaller = python -m PyInstaller --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "PyInstaller nicht gefunden. Installiere..." -ForegroundColor Red
        python -m pip install pyinstaller
    } else {
        Write-Host "OK PyInstaller gefunden" -ForegroundColor Green
    }
} catch {
    Write-Host "ERROR beim Pruefen von PyInstaller" -ForegroundColor Red
    exit 1
}

# 2. Bereinige alte Builds
Write-Host ""
Write-Host "[2/5] Bereinige alte Builds..." -ForegroundColor Yellow
if (Test-Path "dist") {
    Remove-Item -Recurse -Force "dist"
    Write-Host "OK dist/ geloescht" -ForegroundColor Green
}
if (Test-Path "build") {
    Remove-Item -Recurse -Force "build"
    Write-Host "OK build/ geloescht" -ForegroundColor Green
}

# 3. Erstelle EXE mit PyInstaller
Write-Host ""
Write-Host "[3/5] Erstelle EXE..." -ForegroundColor Yellow
Write-Host "(Dies kann einige Minuten dauern...)" -ForegroundColor Gray

$buildCommand = "python -m PyInstaller --onefile --windowed " +
    "--name=Nesk2 " +
    "--add-data `"Database\nesk.db;Database`" " +
    "--hidden-import=customtkinter " +
    "--hidden-import=PIL._tkinter_finder " +
    "--hidden-import=babel.numbers " +
    "Main\main.py"

Invoke-Expression $buildCommand

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR Build fehlgeschlagen" -ForegroundColor Red
    exit 1
}

Write-Host "OK EXE erstellt" -ForegroundColor Green

# 4. Prüfe Ausgabe
Write-Host ""
Write-Host "[4/5] Prüfe Ausgabe..." -ForegroundColor Yellow
if (Test-Path "dist\Nesk2.exe") {
    $exeSize = (Get-Item "dist\Nesk2.exe").Length / 1MB
    $sizeRounded = [math]::Round($exeSize, 2)
    Write-Host "OK Nesk2.exe gefunden ($sizeRounded MB)" -ForegroundColor Green
} else {
    Write-Host "ERROR Nesk2.exe nicht gefunden!" -ForegroundColor Red
    exit 1
}

# 5. Erstelle Deployment-Paket
Write-Host ""
Write-Host "[5/5] Erstelle Deployment-Paket..." -ForegroundColor Yellow

$deployDir = "dist\Nesk2_Deployment"
if (Test-Path $deployDir) {
    Remove-Item -Recurse -Force $deployDir
}
New-Item -ItemType Directory -Path $deployDir | Out-Null

# Kopiere EXE
Copy-Item "dist\Nesk2.exe" -Destination $deployDir

# Kopiere Readme
$readmeContent = @"
# Nesk2 - Portable Version

## Installation

1. Kopiere diesen Ordner an einen beliebigen Ort
2. Doppelklick auf Nesk2.exe
3. Die Anwendung greift automatisch auf die OneDrive-Datenbank zu

## Voraussetzungen

- Windows 10/11
- OneDrive synchronisiert
- Zugriff auf: C:\Users\[USER]\OneDrive - Deutsches Rotes Kreuz...

## Multi-PC Nutzung

Die Anwendung kann auf mehreren PCs gleichzeitig laufen.
Der Datenbank-Lock verhindert Konflikte automatisch.

## Probleme?

Bei Problemen kontaktiere: [Support-Kontakt]

Version: 2.1
Datum: $(Get-Date -Format 'dd.MM.yyyy')
"@

$readmeContent | Out-File -FilePath "$deployDir\README.txt" -Encoding UTF8

Write-Host "OK Deployment-Paket erstellt: $deployDir" -ForegroundColor Green

# Zusammenfassung
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Build erfolgreich!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Dateien:" -ForegroundColor White
Write-Host "  - dist\Nesk2.exe" -ForegroundColor Gray
Write-Host "  - $deployDir\" -ForegroundColor Gray
Write-Host ""
Write-Host "Naechste Schritte:" -ForegroundColor White
Write-Host "  1. Teste Nesk2.exe auf diesem PC" -ForegroundColor Gray
Write-Host "  2. Kopiere auf anderen PC und teste" -ForegroundColor Gray
Write-Host "  3. Pruefe Multi-PC-Funktionalitaet" -ForegroundColor Gray
Write-Host ""
