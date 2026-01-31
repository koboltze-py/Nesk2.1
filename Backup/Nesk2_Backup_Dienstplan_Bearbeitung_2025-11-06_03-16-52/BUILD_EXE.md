# Nesk2 EXE Builder

## Voraussetzungen

```powershell
# PyInstaller installieren
pip install pyinstaller
```

## EXE erstellen

```powershell
# Einfache Variante (ohne spec-File)
pyinstaller --onefile --windowed --name="Nesk2" --add-data "Database;Database" --add-data "Gui;Gui" --add-data "Function;Function" --add-data "Json;Json" Main/main.py

# Mit spec-File (empfohlen)
pyinstaller Nesk2.spec
```

## Ausgabe

Die EXE-Datei wird erstellt in:
- `dist/Nesk2.exe`

## Deployment auf anderen PCs

### Option 1: Direkte Ausführung

1. Kopiere `Nesk2.exe` auf den Ziel-PC
2. Die EXE greift automatisch auf die OneDrive-Datenbank zu:
   ```
   C:\Users\[USER]\OneDrive - Deutsches Rotes Kreuz...\Nesk\Nesk2\Database\nesk.db
   ```

### Option 2: Portable Version mit lokaler Datenbank

1. Erstelle Ordner auf Ziel-PC:
   ```
   C:\Nesk2\
     ├── Nesk2.exe
     ├── Database\
     │   └── nesk.db (Kopie der Datenbank)
     └── Json\
         └── *.json (Konfigurationsdateien)
   ```

2. Die EXE sucht die Datenbank im gleichen Verzeichnis

### Option 3: Netzwerk-Datenbank

1. Stelle sicher, dass alle PCs auf den OneDrive-Ordner zugreifen können
2. Die EXE verwendet automatisch den Datenbank-Lock-Mechanismus
3. Mehrere PCs können gleichzeitig arbeiten

## Problembehebung

### "Modul nicht gefunden"

```powershell
# Alle Abhängigkeiten installieren
pip install customtkinter pillow openpyxl tkcalendar pywin32
```

### "Datenbank nicht gefunden"

Die Anwendung sucht die Datenbank in folgender Reihenfolge:
1. `Database/nesk.db` (relativ zur EXE)
2. OneDrive-Standardpfad
3. Aktuelles Verzeichnis

Stelle sicher, dass mindestens eine dieser Optionen verfügbar ist.

### "DLL Load Failed"

Visual C++ Redistributable erforderlich:
- Download: https://aka.ms/vs/17/release/vc_redist.x64.exe
- Auf Ziel-PC installieren

## Größe reduzieren

```powershell
# UPX-Kompression verwenden
pyinstaller --onefile --windowed --upx-dir="C:\upx" Nesk2.spec
```

## Automatischer Build

```powershell
# Build-Skript erstellen: build.ps1
# Inhalt:
Remove-Item -Recurse -Force dist, build -ErrorAction SilentlyContinue
pyinstaller --clean Nesk2.spec
Write-Host "EXE erstellt: dist/Nesk2.exe"
```

Ausführen:
```powershell
.\build.ps1
```

## Testing

1. Teste EXE auf dem Entwickler-PC
2. Kopiere auf Test-PC (ohne Python-Installation)
3. Prüfe Datenbank-Zugriff
4. Teste Multi-PC-Szenario mit Datenbank-Lock

## Wichtige Hinweise

- ✅ EXE enthält alle Python-Abhängigkeiten
- ✅ Keine Python-Installation auf Ziel-PC nötig
- ✅ Datenbank-Lock funktioniert über OneDrive
- ⚠️ Erste Ausführung kann langsam sein (Windows Defender)
- ⚠️ OneDrive muss synchronisiert sein
- ⚠️ Netzwerkzugriff für Outlook erforderlich

## Größe

- Erwartete EXE-Größe: ~60-80 MB
- Mit UPX-Kompression: ~30-40 MB

## Version

Version: 2.1  
Datum: Januar 2025  
Python: 3.13  
CustomTkinter: 5.x
