# Nesk2 Production Build Script
# Erstellt eine standalone EXE-Datei im Production-Ordner

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Nesk2 Production EXE Builder" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$productionDir = "Nesk2_Production"
$distDir = "$productionDir\dist"
$buildDir = "$productionDir\build"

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

# 2. Bereinige alte Builds im Production-Ordner
Write-Host ""
Write-Host "[2/5] Bereinige alte Builds..." -ForegroundColor Yellow
if (Test-Path $distDir) {
    Remove-Item -Recurse -Force $distDir
    Write-Host "OK $distDir/ geloescht" -ForegroundColor Green
}
if (Test-Path $buildDir) {
    Remove-Item -Recurse -Force $buildDir
    Write-Host "OK $buildDir/ geloescht" -ForegroundColor Green
}

# 3. Erstelle EXE mit PyInstaller
Write-Host ""
Write-Host "[3/5] Erstelle EXE..." -ForegroundColor Yellow
Write-Host "(Dies kann einige Minuten dauern...)" -ForegroundColor Gray

# Hole das absolute Pfad des Projekt-Verzeichnisses und ersetze Backslashes
$projectPath = (Get-Location).Path
$projectPathEscaped = $projectPath.Replace('\', '\\')

# Erstelle temporäre .spec Datei mit korrektem Pfad
$specContent = @"
# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['$projectPathEscaped\\Main\\main.py'],
    pathex=[],
    binaries=[],
    datas=[('$projectPathEscaped\\Database\\nesk.db', 'Database'), ('$projectPathEscaped\\Json', 'Json')],
    hiddenimports=['customtkinter', 'PIL._tkinter_finder', 'babel.numbers'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Nesk2',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
"@

$specContent | Out-File -FilePath "$productionDir\Nesk2.spec" -Encoding UTF8

# Führe PyInstaller mit .spec Datei aus
$buildCommand = "python -m PyInstaller " +
    "--distpath=`"$distDir`" " +
    "--workpath=`"$buildDir`" " +
    "`"$productionDir\Nesk2.spec`""

Invoke-Expression $buildCommand

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR Build fehlgeschlagen" -ForegroundColor Red
    exit 1
}

Write-Host "OK EXE erstellt" -ForegroundColor Green

# 4. Prüfe Ausgabe
Write-Host ""
Write-Host "[4/5] Prüfe Ausgabe..." -ForegroundColor Yellow
if (Test-Path "$distDir\Nesk2.exe") {
    $exeSize = (Get-Item "$distDir\Nesk2.exe").Length / 1MB
    $sizeRounded = [math]::Round($exeSize, 2)
    Write-Host "OK Nesk2.exe gefunden ($sizeRounded MB)" -ForegroundColor Green
} else {
    Write-Host "ERROR Nesk2.exe nicht gefunden!" -ForegroundColor Red
    exit 1
}

# 5. Erstelle Deployment-Paket
Write-Host ""
Write-Host "[5/5] Erstelle Deployment-Paket..." -ForegroundColor Yellow

$deployDir = "$productionDir\Nesk2_Deployment"
if (Test-Path $deployDir) {
    Remove-Item -Recurse -Force $deployDir
}
New-Item -ItemType Directory -Path $deployDir | Out-Null

# Kopiere EXE
Copy-Item "$distDir\Nesk2.exe" -Destination $deployDir

# Erstelle Database-Ordner (wird beim ersten Start verwendet)
New-Item -ItemType Directory -Path "$deployDir\Database" -Force | Out-Null

# Kopiere Readme
$readmeContent = @"
# Nesk2 - Production Version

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

## Wichtig

Diese Version ist unabhängig von der Entwicklungsumgebung und
kann auf jedem Windows-PC ohne Python-Installation ausgeführt werden.

## Probleme?

Bei Problemen kontaktiere: IT-Support DRK Flughafen

Version: 2.1 Production
Datum: $(Get-Date -Format 'dd.MM.yyyy HH:mm')
"@

$readmeContent | Out-File -FilePath "$deployDir\README.txt" -Encoding UTF8

# Erstelle Start-Anleitung
$startAnleitung = @"
=== NESK2 STARTEN ===

1. Öffne diesen Ordner
2. Doppelklick auf "Nesk2.exe"
3. Warten bis das Programm lädt (kann 5-10 Sekunden dauern)

Das war's! Die Anwendung ist sofort einsatzbereit.

HINWEIS: Beim ersten Start kann Windows SmartScreen eine
Warnung anzeigen. Klicke auf "Weitere Informationen" und
dann auf "Trotzdem ausführen".
"@

$startAnleitung | Out-File -FilePath "$deployDir\START.txt" -Encoding UTF8

Write-Host "OK Deployment-Paket erstellt: $deployDir" -ForegroundColor Green

# Zusammenfassung
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Build erfolgreich!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Dateien:" -ForegroundColor White
Write-Host "  - $distDir\Nesk2.exe" -ForegroundColor Gray
Write-Host "  - $deployDir\" -ForegroundColor Gray
Write-Host ""
Write-Host "Der Production-Build ist getrennt vom Development-Build!" -ForegroundColor Yellow
Write-Host ""
Write-Host "Naechste Schritte:" -ForegroundColor White
Write-Host "  1. Teste Nesk2.exe auf diesem PC" -ForegroundColor Gray
Write-Host "  2. Kopiere $deployDir auf USB-Stick" -ForegroundColor Gray
Write-Host "  3. Teste auf anderem PC" -ForegroundColor Gray
Write-Host "  4. Pruefe Multi-PC-Funktionalitaet" -ForegroundColor Gray
Write-Host ""
