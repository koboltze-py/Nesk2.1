# AOCC und Checklisten Update - Dokumentation

## Übersicht der Änderungen

### 1. AOCC als Hauptnavigationspunkt

**Was wurde geändert:**
- AOCC wurde aus dem Checklisten-Untermenü entfernt
- AOCC ist jetzt ein eigenständiger Button in der Sidebar (neben Ereignisse, Fahrzeuge, etc.)
- Der Dateipfad ist jetzt in den Einstellungen konfigurierbar

**Implementierung:**
- `Gui/main_window.py`: AOCC-Button zur Hauptnavigation hinzugefügt
- `Function/settings_manager.py`: Neues Setting `aocc_pfad` mit Standardwert:
  ```
  Daten/AOCC/AOCC Lagebericht.xlsm
  ```

**Nutzung:**
1. Klicke auf "📊 AOCC" in der Sidebar (nach Aktivierung der Tagesübersicht)
2. Es erscheint eine große Kachel mit der AOCC-Datei
3. Klicke auf "📂 Datei öffnen" um die Excel-Datei zu öffnen

**Einstellungen ändern:**
- Der AOCC-Pfad kann in den Einstellungen angepasst werden
- Standard: `Daten/AOCC/AOCC Lagebericht.xlsm`

---

### 2. Checklisten zeigt jetzt Drucksachen-Ordner

**Was wurde geändert:**
- Der "Checklisten"-Button öffnet nicht mehr ein Untermenü
- Stattdessen werden alle Dateien aus dem Drucksachen-Ordner als Kacheln angezeigt
- Jede Kachel hat Buttons zum Öffnen und Drucken

**Implementierung:**
- `Gui/main_window.py`: Neue Methode `show_checklisten_view()`
- Zeigt alle Dateien aus `drucksachen_pfad` (konfigurierbar in Einstellungen)
- Unterstützt PDF, Word, Excel und andere Dateitypen

**Kachel-Features:**
- **Icon nach Dateityp:**
  - 📕 PDF-Dateien (rot)
  - 📘 Word-Dateien (blau)
  - 📗 Excel-Dateien (grün)
  - 📄 Andere Dateien (grau)
  
- **Zwei Aktionen:**
  - 📂 Öffnen: Öffnet die Datei mit dem Standard-Programm
  - 🖨️ Drucken: Sendet die Datei direkt an den Drucker

**Layout:**
- Automatisches Grid-Layout (max. 3 Kacheln pro Zeile)
- Scrollbar wenn viele Dateien vorhanden
- Dateien alphabetisch sortiert

---

### 3. Einstellungen

**Neue Einstellungen in `Json/settings.json`:**

```json
{
  "aocc_pfad": "C:\\Users\\...\\Nesk2\\Daten\\AOCC\\AOCC Lagebericht.xlsm",
  "drucksachen_pfad": "C:\\Users\\...\\Nesk2\\Daten\\Drucksachen"
}
```

**Getter/Setter in `settings_manager.py`:**
- `get_aocc_pfad()` / `set_aocc_pfad(pfad)`
- `get_drucksachen_pfad()` / `set_drucksachen_pfad(pfad)`

---

### 4. EXE-Datei

**PyInstaller-Änderungen:**
- Der `Daten`-Ordner wird jetzt in die EXE eingebettet
- Neue Build-Parameter: `--add-data "Daten;Daten"`
- AOCC und Drucksachen-Dateien sind somit im EXE enthalten

**Build-Command:**
```powershell
python -m PyInstaller --onefile --windowed --name=Nesk2 --icon=NONE \
  --add-data "Database;Database" \
  --add-data "Function;Function" \
  --add-data "Gui;Gui" \
  --add-data "Json;Json" \
  --add-data "Daten;Daten" \
  --hidden-import=customtkinter \
  --hidden-import=PIL \
  --hidden-import=openpyxl \
  --hidden-import=docx \
  --hidden-import=tkcalendar \
  --hidden-import=win32com.client \
  Main/main.py
```

**Neue EXE-Datei:**
- Datei: `dist/Nesk2.exe`
- Größe: ~48.5 MB (vorher ~47.7 MB)
- Erstellt: 01.11.2025 18:49:51

---

## Geänderte Dateien

### 1. `Function/settings_manager.py`
- Neue Einstellung: `aocc_pfad`
- Standard: `Daten/AOCC/AOCC Lagebericht.xlsm`
- Methoden: `get_aocc_pfad()`, `set_aocc_pfad()`

### 2. `Gui/main_window.py`

**Sidebar-Änderungen:**
- AOCC aus Checklisten-Untermenü entfernt
- AOCC als Hauptnavigationspunkt hinzugefügt
- Checklisten-Toggle-Funktion entfernt
- `checklisten_container` und zugehörige Variablen entfernt

**Neue Methoden:**
- `show_aocc_view()`: Zeigt AOCC-Datei als einzelne große Kachel
- `show_checklisten_view()`: Zeigt alle Drucksachen-Dateien als Grid
- `_create_file_tile()`: Erstellt Datei-Kacheln mit Icon, Name und Buttons
- `_oeffne_datei()`: Öffnet Dateien mit os.startfile()
- `_drucke_datei()`: Druckt Dateien mit os.startfile(..., "print")

**Entfernte Methoden:**
- `toggle_checklisten()`: Nicht mehr benötigt
- `_oeffne_aocc_datei()`: Ersetzt durch `_oeffne_datei()`

---

## Verwendung

### AOCC öffnen:
1. Klicke "🏠 Tagesübersicht" in der Sidebar
2. Klicke "📊 AOCC"
3. Klicke auf die AOCC-Kachel oder "📂 Datei öffnen"

### Checklisten/Drucksachen anzeigen:
1. Klicke "🏠 Tagesübersicht" in der Sidebar
2. Klicke "📄 Checklisten"
3. Alle Dateien aus dem Drucksachen-Ordner werden angezeigt
4. Klicke "📂 Öffnen" zum Anzeigen oder "🖨️ Drucken" zum Drucken

### Pfade ändern:
1. Öffne `Json/settings.json`
2. Ändere `aocc_pfad` oder `drucksachen_pfad`
3. Speichere und starte die App neu

---

## Technische Details

### Datei-Handling
- **Öffnen:** `os.startfile(pfad)` - Windows-Standard-Programm
- **Drucken:** `os.startfile(pfad, "print")` - Direkt zum Drucker

### Fehlerbehandlung
- Fehlende AOCC-Datei: Fehlermeldung mit Hinweis auf Einstellungen
- Fehlender Drucksachen-Ordner: Fehlermeldung mit Hinweis auf Einstellungen
- Fehler beim Öffnen/Drucken: Dialog mit Fehlerbeschreibung

### Performance
- Lazy Loading: Dateien werden nur bei Ansichtsaufruf geladen
- Keine automatische Aktualisierung (Neuaufruf der Ansicht erforderlich)

---

## Fehlerbehebung

### AOCC-Datei wird nicht gefunden
**Problem:** "❌ Datei nicht gefunden" Meldung

**Lösung:**
1. Prüfe ob die Datei existiert: `Daten/AOCC/AOCC Lagebericht.xlsm`
2. Öffne `Json/settings.json`
3. Prüfe/Korrigiere `aocc_pfad`
4. Stelle sicher dass der Pfad absolut ist (mit voller Laufwerksangabe)

### Keine Dateien im Checklisten-Bereich
**Problem:** "Keine Dateien im Drucksachen-Ordner gefunden"

**Lösung:**
1. Prüfe ob der Ordner existiert: `Daten/Drucksachen`
2. Füge Dateien zum Ordner hinzu (PDF, Word, Excel, etc.)
3. Aktualisiere die Ansicht (erneut auf "Checklisten" klicken)

### Drucken funktioniert nicht
**Problem:** Fehler beim Drucken

**Lösung:**
1. Prüfe ob ein Standarddrucker eingerichtet ist
2. Öffne die Datei manuell und versuche zu drucken
3. Manche Dateitypen unterstützen kein direktes Drucken
4. Alternative: Datei öffnen und dann über Programm drucken

---

## Aktualisiert: 01.11.2025 18:50 Uhr
**Version:** Nesk2 mit AOCC/Checklisten-Update
**EXE-Build:** 01.11.2025 18:49:51
