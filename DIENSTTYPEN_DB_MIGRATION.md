# Diensttypen-Migration: JSON → Datenbank

## Übersicht
Die Diensttypen-Verwaltung wurde von JSON-Dateien auf eine Datenbank-basierte Lösung umgestellt.

## Änderungen

### 1. Neue Datenbank-Tabelle: `diensttypen`

```sql
CREATE TABLE diensttypen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kuerzel TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    typ TEXT NOT NULL CHECK(typ IN ('betreuer', 'dispo')),
    exportieren INTEGER DEFAULT 1,
    uhrzeit_anzeigen INTEGER DEFAULT 1,
    beschreibung TEXT,
    sortierung INTEGER DEFAULT 0,
    aktiv INTEGER DEFAULT 1,
    erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    aktualisiert_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

**Felder:**
- `kuerzel`: Eindeutiges Kürzel (z.B. 'T', 'DT')
- `name`: Voller Name (z.B. 'Tagdienst')
- `typ`: 'betreuer' oder 'dispo'
- `exportieren`: Im Word-Export anzeigen (1/0)
- `uhrzeit_anzeigen`: Uhrzeit im Export anzeigen (1/0)
- `beschreibung`: Optionale Beschreibung
- `sortierung`: Reihenfolge in der Anzeige
- `aktiv`: Dienst aktiv/inaktiv (Soft Delete)

### 2. Neue Database Handler Methoden

**`Database/db_handler.py`:**
- `add_diensttyp(kuerzel, name, typ, **kwargs)` - Neuen Diensttyp hinzufügen
- `get_all_diensttypen(nur_aktive=True)` - Alle Diensttypen abrufen
- `get_diensttyp_by_kuerzel(kuerzel)` - Einen Diensttyp abrufen
- `update_diensttyp(kuerzel, **kwargs)` - Diensttyp aktualisieren
- `delete_diensttyp(kuerzel, soft_delete=True)` - Diensttyp löschen/deaktivieren
- `get_diensttypen_by_typ(typ)` - Kürzel-Liste nach Typ (betreuer/dispo)

### 3. Migrations-Skript

**`migrate_diensttypen.py`:**
- Importiert alle Diensttypen aus `Json/dienstplan_config.json`
- Erkennt automatisch Typ (Betreuer/Dispo)
- Übernimmt Export-Einstellungen
- Validiert Import mit Statistiken

**Ausführung:**
```bash
python migrate_diensttypen.py
```

**Ausgabe:**
```
✓ Migration abgeschlossen!
  Erfolgreich importiert: 17
  Fehler: 0

📊 Datenbank enthält jetzt 17 Diensttypen:
  - Betreuer: 12 (T, T10, N, N10, NF, FB1, FB2, FB, LG, ZBV, NE, R)
  - Dispo: 5 (DT, DT3, DN, DN3, D)
```

### 4. UI-Änderungen

**`Gui/main_window.py` - Einstellungen → Dienst-Typen:**

**Vorher:**
- JSON-Datei manuell bearbeiten
- Speichern-Button erforderlich
- Änderungen nur lokal (OneDrive-Sync verzögert)

**Nachher:**
- Datenbank-basiert
- Automatisches Speichern bei jeder Änderung
- Sofort auf allen PCs verfügbar
- ➕ Neuer Dienst-Typ Button
- 🗑️ Löschen (Soft Delete)
- 🔄 Aktualisieren Button

**Features:**
- Checkbox-Änderungen werden sofort gespeichert
- Neue Dienste über Dialog hinzufügen
- Dienste deaktivieren statt löschen
- Automatische Validierung

### 5. Parser-Änderungen

**`Function/dienstplan_parser.py`:**

**Vorher:**
```python
parser = DienstplanParser(excel_pfad)
```

**Nachher:**
```python
parser = DienstplanParser(excel_pfad, db=self.db)
```

- Lädt Diensttypen aus Datenbank
- Fallback auf Standardwerte wenn keine DB
- Keine JSON-Abhängigkeit mehr

### 6. Betroffene Dateien

**Geändert:**
- `Database/db_handler.py` - Neue Methoden, Schema-Update
- `Gui/main_window.py` - UI und Logik umgestellt
- `Function/dienstplan_parser.py` - DB-Anbindung
- `Function/dashboard.py` - Parser mit DB aufrufen

**Neu:**
- `migrate_diensttypen.py` - Migrations-Skript

**Veraltet (Backup behalten):**
- `Json/dienstplan_config.json` - Wird nicht mehr verwendet

## Vorteile der Datenbank-Lösung

### 1. Zentralisierung
- **Vorher:** JSON-Datei auf OneDrive, Sync-Verzögerungen möglich
- **Nachher:** SQLite-Datenbank, sofort konsistent auf allen PCs

### 2. Benutzerfreundlichkeit
- **Vorher:** JSON manuell editieren, Syntax-Fehler möglich
- **Nachher:** Grafische Oberfläche, Validierung, keine Fehler

### 3. Wartbarkeit
- **Vorher:** Konfiguration verstreut (JSON + Code)
- **Nachher:** Alles in Datenbank, Code nur für Logik

### 4. Flexibilität
- Dienste können zur Laufzeit hinzugefügt werden
- Keine App-Neustart erforderlich
- Änderungen sofort verfügbar

### 5. Audit-Trail
- Zeitstempel für Erstellung/Änderung
- Soft Delete (deaktivieren statt löschen)
- Historische Daten bleiben erhalten

## Verwendung

### Neuen Diensttyp hinzufügen

```python
# In Python-Code:
diensttyp_id = db.add_diensttyp(
    kuerzel='TB',
    name='Tagdienst Bereitschaft',
    typ='betreuer',
    exportieren=True,
    uhrzeit_anzeigen=True,
    beschreibung='Bereitschaftsdienst tagsüber'
)
```

**In der UI:**
1. Einstellungen → Dienst-Typen
2. ➕ Neuer Dienst-Typ
3. Felder ausfüllen
4. 💾 Speichern

### Diensttyp aktualisieren

```python
# Export-Flag ändern:
db.update_diensttyp('TB', exportieren=False)

# Mehrere Felder:
db.update_diensttyp('TB', 
    name='Tagdienst Bereitschaft NEU',
    beschreibung='Aktualisierte Beschreibung'
)
```

### Diensttyp löschen

```python
# Soft Delete (empfohlen):
db.delete_diensttyp('TB', soft_delete=True)

# Hard Delete (Daten permanent entfernen):
db.delete_diensttyp('TB', soft_delete=False)
```

### Diensttypen abrufen

```python
# Alle aktiven:
alle = db.get_all_diensttypen()

# Auch inaktive:
alle = db.get_all_diensttypen(nur_aktive=False)

# Nur Betreuer-Kürzel:
betreuer = db.get_diensttypen_by_typ('betreuer')

# Einen bestimmten:
dienst = db.get_diensttyp_by_kuerzel('T')
```

## Migration durchführen

**Schritte:**

1. **Anwendung schließen**
   ```bash
   # Alle NESK2-Instanzen beenden
   ```

2. **Migration ausführen**
   ```bash
   python migrate_diensttypen.py
   ```

3. **Ausgabe prüfen**
   - Erfolgszähler: Sollte alle Dienste zeigen
   - Fehler: Sollte 0 sein
   - Statistiken: Betreuer/Dispo-Aufteilung

4. **Anwendung starten**
   ```bash
   python Main/main.py
   ```

5. **Verifizieren**
   - Einstellungen → Dienst-Typen öffnen
   - Alle Dienste sollten sichtbar sein
   - Checkboxen funktionieren
   - Neue Dienste können hinzugefügt werden

## Rückgängig machen (Rollback)

Falls Probleme auftreten:

1. **Datenbank zurücksetzen:**
   ```sql
   -- In SQLite:
   DELETE FROM diensttypen;
   ```

2. **JSON wiederherstellen:**
   - `Json/dienstplan_config.json` liegt noch vor
   - Code auf alte Version zurücksetzen
   - Datenbank-Methoden deaktivieren

3. **Backup verwenden:**
   ```bash
   # Datenbank-Backup von vor Migration:
   cp Database/NESK2_Backup_*.db Database/NESK2.db
   ```

## Kompatibilität

**Abwärtskompatibilität:**
- DienstplanParser hat Fallback auf Standardwerte
- Funktioniert auch ohne Datenbank
- Bestehende Excel-Dateien kompatibel

**Aufwärtskompatibilität:**
- JSON-Datei wird nicht mehr gelesen
- Alle Komponenten nutzen Datenbank
- Alte Backups verwenden noch JSON

## Testing

**Getestet:**
- ✅ Migrations-Skript erfolgreich
- ✅ Anwendung startet ohne Fehler
- ✅ Einstellungen → Dienst-Typen zeigt Daten
- ✅ Checkboxen speichern sofort
- ✅ Neuer Dienst-Dialog funktioniert
- ✅ Löschen (Soft Delete) funktioniert
- ✅ DienstplanParser lädt aus DB

**Zu testen:**
- [ ] Excel-Import mit neuen Diensten
- [ ] Word-Export mit geänderten Einstellungen
- [ ] Multi-PC Synchronisation
- [ ] Performance bei vielen Diensttypen

## Bekannte Einschränkungen

1. **Ausgeschlossene Namen:**
   - Noch nicht in Datenbank
   - Verbleibt im Parser als Konstante
   - TODO: Eigene Tabelle erstellen

2. **Export-Konfiguration:**
   - `uhrzeit_anzeigen` und `exportieren` in DB
   - Weitere Optionen können hinzugefügt werden

3. **Migration-Wiederholung:**
   - Warnung wenn Daten existieren
   - Manuelle Bestätigung erforderlich

## Zukünftige Erweiterungen

1. **Ausgeschlossene Namen in DB**
   ```sql
   CREATE TABLE ausgeschlossene_namen (
       id INTEGER PRIMARY KEY,
       name TEXT NOT NULL UNIQUE
   )
   ```

2. **Dienst-Historie**
   ```sql
   CREATE TABLE diensttypen_historie (
       id INTEGER PRIMARY KEY,
       diensttyp_id INTEGER,
       aenderung TEXT,
       geaendert_von TEXT,
       geaendert_am TIMESTAMP
   )
   ```

3. **Berechtigungen**
   - Nur Admin darf Dienste ändern
   - User-Tabelle mit Rollen

4. **Import/Export**
   - JSON-Export für Backup
   - Excel-Import für Bulk-Änderungen

## Support

Bei Problemen:

1. **Log-Dateien prüfen**
   - Konsolen-Ausgabe beim Start
   - Fehlermeldungen in UI

2. **Datenbank prüfen**
   ```bash
   sqlite3 Database/NESK2.db
   SELECT * FROM diensttypen;
   ```

3. **Migration erneut ausführen**
   ```bash
   python migrate_diensttypen.py
   # Bestätigen mit 'j'
   ```

4. **Backup wiederherstellen**
   - Siehe "Rückgängig machen" oben

## Datum der Migration
**10. Dezember 2024**

## Version
**NESK2 - Diensttypen DB v1.0**
