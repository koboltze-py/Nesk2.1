# Telefonnummern-Verwaltung: SQL-Migration

## ✅ Abgeschlossen

### 1. SQL-Tabellen erstellt (db_handler.py)
- `telefonnummern`: Speichert alle normalen Telefonnummern
  - Spalten: id, gruppe, name, nummer, cic, gate, typ, sortierung
- `wichtige_telefonnummern`: Speichert wichtige Nummern
  - Spalten: id, name, nummer, sortierung

### 2. CRUD-Funktionen implementiert (db_handler.py)
**Normale Telefonnummern:**
- `get_all_telefonnummern_grouped()` - Lädt alle Nummern gruppiert
- `add_telefonnummer()` - Fügt neue Nummer hinzu
- `update_telefonnummer()` - Aktualisiert Nummer
- `update_telefonnummer_by_name_nummer()` - Update nach Name+Nummer
- `delete_telefonnummer()` - Löscht Nummer
- `delete_telefonnummer_by_name_nummer()` - Löscht nach Name+Nummer

**Wichtige Telefonnummern:**
- `get_all_wichtige_telefonnummern()` - Lädt alle wichtigen Nummern
- `add_wichtige_telefonnummer()` - Fügt wichtige Nummer hinzu
- `update_wichtige_telefonnummer()` - Aktualisiert wichtige Nummer
- `update_wichtige_telefonnummer_by_name()` - Update nach Name
- `delete_wichtige_telefonnummer()` - Löscht wichtige Nummer
- `delete_wichtige_telefonnummer_by_name()` - Löscht nach Name

### 3. Excel-Import durchgeführt
- Import-Script: `Function/telefonnummern_import.py`
- **Erfolgreich importiert:**
  - 139 normale Telefonnummern
  - 9 wichtige Telefonnummern
- Daten jetzt in SQL-Datenbank verfügbar

### 4. _load_wichtige_nummern() auf SQL umgestellt
- Primär: Lädt aus SQL-Datenbank
- Fallback: Lädt aus Excel wenn Setting aktiviert
- Setting: `telefonnummern_excel_fallback` (Boolean)

## 🔄 Noch zu tun

### main_window.py - Verbleibende Funktionen umstellen

Die folgenden Funktionen müssen noch auf SQL umgestellt werden:

1. **_add_to_wichtige_nummern()** (Zeile ~5312)
   - Statt Excel: `self.db.add_wichtige_telefonnummer(name, nummer)`
   
2. **_save_wichtige_nummer_to_excel()** (wird nicht mehr benötigt)
   - Ersetzen durch: `self.db.update_wichtige_telefonnummer_by_name()`
   
3. **_delete_wichtige_nummer()** (Zeile ~5535)
   - Statt Excel: `self.db.delete_wichtige_telefonnummer_by_name(name)`
   
4. **_edit_wichtige_nummer()** (Zeile ~5500)
   - Statt Excel: `self.db.update_wichtige_telefonnummer_by_name()`
   
5. **_edit_normale_nummer()** (Zeile ~5547)
   - Statt Excel: `self.db.update_telefonnummer_by_name_nummer()`
   
6. **_delete_normale_nummer()** (Zeile ~5600)
   - Statt Excel: `self.db.delete_telefonnummer_by_name_nummer()`

7. **Telefonnummern laden in show_telefonnummern()**
   - Aktuell: TelefonnummernParser
   - SQL: `self.db.get_all_telefonnummern_grouped()`

### Einstellungen hinzufügen

In der Einstellungs-Ansicht folgende Option ergänzen:

```python
# Telefonnummern-Sektion
tel_section = ctk.CTkFrame(settings_scroll)
tel_section.pack(fill="x", padx=20, pady=10)

ctk.CTkLabel(
    tel_section,
    text="📞 Telefonnummern",
    font=("Arial", 16, "bold")
).pack(anchor="w", pady=5)

# Excel-Fallback Checkbox
excel_fallback_var = ctk.BooleanVar(
    value=self.settings_mgr.get('telefonnummern_excel_fallback', False)
)
ctk.CTkCheckBox(
    tel_section,
    text="Telefonnummern aus Excel laden (Fallback-Modus)",
    variable=excel_fallback_var,
    command=lambda: self.settings_mgr.set(
        'telefonnummern_excel_fallback',
        excel_fallback_var.get()
    )
).pack(anchor="w", padx=10, pady=5)

ctk.CTkLabel(
    tel_section,
    text="Aktivieren Sie diese Option, wenn Telefonnummern\naus den Excel-Dateien statt der Datenbank geladen werden sollen.",
    font=("Arial", 10),
    text_color="gray"
).pack(anchor="w", padx=10, pady=5)
```

## 🎯 Vorteile der SQL-Lösung

1. **Performance**: Schnellerer Zugriff als Excel-Parsing
2. **Konsistenz**: Kein gleichzeitiger Excel-Zugriff nötig
3. **Skalierbar**: Einfach erweiterbar um weitere Felder
4. **Multi-User**: Besser für mehrere gleichzeitige Nutzer
5. **Backup**: Teil der zentralen Datenbank
6. **Fallback**: Excel bleibt als Sicherheit verfügbar

## 📝 Anleitung zur vollständigen Umstellung

### Schritt 1: Excel-Funktionen identifizieren
```bash
grep -n "wichtige_tel_pfad\|telefonnummern_pfad\|openpyxl" Gui/main_window.py
```

### Schritt 2: Durch SQL-Aufrufe ersetzen
Beispiel:
```python
# Alt (Excel):
from openpyxl import load_workbook
wb = load_workbook(wichtige_tel_pfad)
ws = wb['Sheet1']
# ... Excel-Operationen ...

# Neu (SQL):
wichtige = self.db.get_all_wichtige_telefonnummern()
```

### Schritt 3: Fallback-Logik
```python
use_excel = self.settings_mgr.get('telefonnummern_excel_fallback', False)

if not use_excel:
    # SQL-Operationen
    try:
        result = self.db.get_all_wichtige_telefonnummern()
    except:
        use_excel = True

if use_excel:
    # Excel-Fallback
    pass
```

### Schritt 4: Testen
1. Normal-Betrieb (SQL): Funktionen testen
2. Excel-Fallback aktivieren: Funktionen erneut testen
3. Import wiederholen bei Bedarf: `python Function/telefonnummern_import.py`

## 🔧 Nützliche SQL-Abfragen (Debug)

```sql
-- Anzahl Nummern
SELECT COUNT(*) FROM telefonnummern;
SELECT COUNT(*) FROM wichtige_telefonnummern;

-- Alle Gruppen
SELECT DISTINCT gruppe FROM telefonnummern;

-- Wichtige Nummern
SELECT * FROM wichtige_telefonnummern ORDER BY sortierung;

-- Nummern einer Gruppe
SELECT * FROM telefonnummern WHERE gruppe = 'Check-In Eurowings' ORDER BY sortierung;
```

## ⚠️ Wichtige Hinweise

1. **Backup**: Vor Umstellung Backup erstellen!
2. **Excel-Dateien**: Bleiben für Fallback erhalten
3. **Migration**: Nur einmalig durchführen (bereits erledigt)
4. **Settings**: Excel-Fallback standardmäßig AUS (False)
5. **Testing**: Alle CRUD-Operationen testen

## 📦 Dateien

- `Database/db_handler.py` - SQL-Funktionen ✅
- `Function/telefonnummern_import.py` - Import-Script ✅
- `Gui/main_window.py` - UI-Anpassungen 🔄 (teilweise)
- `Database/nesk.db` - Datenbank mit importierten Nummern ✅
