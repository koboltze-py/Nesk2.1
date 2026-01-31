# Nesk2 - Update-Informationen

## Update vom: 06.11.2025 03:30 Uhr

### ✅ Neue Features

#### 1. Hilfe-Button (❓)
- **Speicherort**: Sidebar, oberhalb der Einstellungen
- **Funktion**: Öffnet umfassende Hilfe-Dialog mit allen Programmfunktionen
- **Inhalt**:
  * Detaillierte Beschreibung aller Module
  * Tipps & Hinweise zur Nutzung
  * Versionsinformationen
- **Dialog**: `Gui/hilfe_dialog.py`

#### 2. Dienstplan-Button Umleitung
- **Änderung**: "✏️ Dienstplan bearbeiten" öffnet jetzt Popup mit Ordnerbaum
- **Funktion**: Zeigt Ordnerstruktur der Tagesdienstpläne
- **Pfad**: `C:\...\04_Tagesdienstpläne`
- **Features**:
  * Rekursive Ordner-Navigation
  * Doppelklick zum Öffnen von .xlsx-Dateien
  * Automatisches Laden in Dienstplan-View
  * Größere Schrift für bessere Lesbarkeit (12pt)
- **Dialog**: `Gui/dienstplan_ordner_dialog.py`

### 📦 Backup

**Speicherort**: `Backup\Nesk2_Hilfe_20251106_032938`

**Inhalt**:
- Database/ (alle .db Dateien)
- Function/ (Parser, DB-Funktionen)
- Gui/ (inkl. neue Dialoge: hilfe_dialog.py, dienstplan_ordner_dialog.py)
- Json/ (JSON-Dateien)
- Main/ (main.py - Entry Point)
- Alle Test- und Hilfsskripte

### 🚀 EXE-Datei

**Speicherort**: `dist\Nesk2.exe`
**Größe**: 56,3 MB
**Build-Zeit**: 06.11.2025 03:30 Uhr

**Enthält**:
- ✅ Hilfe-Dialog mit allen Funktionen
- ✅ Dienstplan-Ordnerbaum-Dialog
- ✅ Alle bisherigen Features (Dienstplan-Bearbeitung, etc.)
- ✅ CustomTkinter UI
- ✅ Excel-Verarbeitung (openpyxl)
- ✅ Word-Dokumente (python-docx)
- ✅ Bildverarbeitung (Pillow)

### 🎨 UI-Änderungen

#### Sidebar
```
🏠 Tagesübersicht
  📋 Ereignisse
  🚗 Fahrzeuge
  ...
─────────────────
❓ Hilfe           <- NEU
⚙️ Einstellungen
📋 Dienstplan laden
✏️ Dienstplan bearbeiten  <- Jetzt mit Popup-Dialog
```

### 💻 Technische Details

#### Neue Dateien:
1. `Gui/hilfe_dialog.py` (265 Zeilen)
   - CTkToplevel Dialog
   - Scrollbarer Inhalt
   - Alle Funktionen dokumentiert

2. `Gui/dienstplan_ordner_dialog.py` (241 Zeilen)
   - TTK Treeview mit CustomTkinter
   - Rekursive Ordner-Navigation
   - Doppelklick-Handler für Dateien

#### Geänderte Dateien:
1. `Gui/main_window.py`
   - Zeile ~280: Hilfe-Button hinzugefügt
   - Zeile ~305: Dienstplan-Button umgeleitet
   - Zeile ~9041: `show_hilfe()` Methode
   - Zeile ~9047: `show_dienstplan_popup()` Methode

### 📝 Verwendung

#### Hilfe-Button:
1. Klick auf "❓ Hilfe" in der Sidebar
2. Dialog öffnet sich mit allen Funktionen
3. Scrollen durch Funktionsbeschreibungen
4. "Schließen" zum Beenden

#### Dienstplan-Button:
1. Klick auf "✏️ Dienstplan bearbeiten"
2. Popup öffnet sich mit Ordnerbaum
3. Navigation durch Ordner (📁 = Ordner, 📄 = Datei)
4. Doppelklick auf .xlsx-Datei zum Öffnen
5. Oder: "Öffnen"-Button für ausgewählte Datei
6. Datei wird automatisch in Dienstplan-View geladen

### 🔄 Workflow

**Dienstplan bearbeiten - Neuer Ablauf:**
```
1. "✏️ Dienstplan bearbeiten" klicken
   ↓
2. Ordnerbaum-Dialog öffnet sich
   ↓
3. Ordner durchsuchen (z.B. "11_November")
   ↓
4. Datei auswählen (z.B. "06.11.2025.xlsx")
   ↓
5. Doppelklick oder "Öffnen"
   ↓
6. Dienstplan-View mit geladener Datei
   ↓
7. Bearbeiten, Speichern wie gewohnt
```

### ⚠️ Wichtige Hinweise

1. **Backup**: Altes System liegt in `Backup\Nesk2_Hilfe_20251106_032938`
2. **EXE**: Benötigt weiterhin `Database`, `Json`, `Daten` Ordner im selben Verzeichnis
3. **Kompatibilität**: Alle alten Funktionen bleiben erhalten
4. **Dienstplan laden**: "📋 Dienstplan laden" Button funktioniert weiterhin wie vorher

### 🐛 Bekannte Probleme
- Keine neuen Probleme bekannt
- Alle vorherigen Features funktionieren normal

### 📊 Statistik
- **Neue Zeilen Code**: ~500
- **Neue Dateien**: 2
- **Geänderte Dateien**: 2
- **Build-Zeit**: ~31 Sekunden
- **Tests**: Manuell durchgeführt

### 🎯 Nächste Schritte
1. EXE testen auf Zielrechner
2. Hilfe-Dialog mit weiteren Infos erweitern (falls gewünscht)
3. Feedback zur neuen Navigation einholen

### 📞 Support
Bei Problemen:
1. Backup wiederherstellen: `Backup\Nesk2_Hilfe_20251106_032938`
2. Python direkt starten: `python Main/main.py`
3. Logs im Terminal prüfen

---
**Version**: 2.0.1
**Build**: 06.11.2025_03:30
**© 2025 DRK Köln e.V.**
