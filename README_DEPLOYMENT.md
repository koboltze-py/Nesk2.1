# Nesk2 - Deployment Information

## Erstellt am: 06.11.2025 03:21 Uhr

### ✅ Backup
- **Speicherort**: `Backup\Nesk2_20251106_031947`
- **Inhalt**: Database, Function, Gui, Json, Main + alle Python-Skripte
- **Status**: Erfolgreich erstellt

### ✅ EXE-Datei
- **Speicherort**: `dist\Nesk2.exe`
- **Größe**: 56,3 MB
- **Typ**: Windows Standalone Executable (ohne Python-Installation lauffähig)
- **Status**: Erfolgreich erstellt

### 📋 Installation
1. Die Datei `Nesk2.exe` aus dem `dist` Ordner kopieren
2. An gewünschten Ort verschieben
3. **WICHTIG**: Die folgenden Ordner müssen sich im gleichen Verzeichnis wie die EXE befinden:
   - `Database/` (Datenbank-Dateien)
   - `Json/` (JSON-Konfigurationen)
   - `Daten/` (Logo, Vordrucke, etc.)

### 🔄 Neue Features in dieser Version
#### Dienstplan Bearbeiten:
- ✅ Gelbe Farberkennung (Bulmorfahrer) - beide Spalten (Name + Dienst)
- ✅ Rote Farberkennung (Kranke)
- ✅ Ordnerbaum zur Navigation durch Dienstpläne
- ✅ Bulmor-Toggle (ändert nur Farbe)
- ✅ Krank-Toggle (ändert Text zu "K", färbt rot)
- ✅ Rückgängig-Funktion (entfernt Farbmarkierungen)
- ✅ "Excel öffnen" Button
- ✅ Persistenter Tabelleninhalt beim Tab-Wechsel
- ✅ Struktur-erhaltende Speicherung (keine Zeilen werden gelöscht)

### 🗂️ Backup-Ordner Struktur
```
Backup\Nesk2_20251106_031947\
├── Database\      (alle .db Dateien)
├── Function\      (Parser, DB-Funktionen)
├── Gui\           (main_window.py mit allen Features)
├── Json\          (JSON-Dateien)
├── Main\          (main.py - Entry Point)
└── *.py          (Alle Test- und Hilfsskripte)
```

### 📝 Technische Details
- **Python Version**: 3.13.9
- **Hauptbibliotheken**:
  - CustomTkinter 5.2.2
  - openpyxl (Excel-Dateien)
  - python-docx (Word-Dokumente)
  - Pillow (Bildverarbeitung)
  - tkcalendar (Kalender-Widget)

### 🐛 Bekannte Einschränkungen
- Die EXE benötigt die Ordner `Database`, `Json`, `Daten` im selben Verzeichnis
- Erststart kann etwas länger dauern (Windows Defender Scan)
- Einige leere Dienst-Felder sind korrekt (kranke Mitarbeiter = rote Markierung)

### 💾 Bei Problemen
1. Backup liegt in `Backup\Nesk2_20251106_031947`
2. EXE-Rebuild mit: `python -m PyInstaller Nesk2.spec`
3. Python-Start direkt: `python Main/main.py`

### 📞 Support
- Debug-Logging aktiviert (Terminal-Ausgaben bei Dienstplan-Laden/Speichern)
- Excel-Struktur wird vollständig erhalten
- Änderungen werden nur auf Zellebene vorgenommen
