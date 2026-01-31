# Automatische Dienstplan-Aktualisierung

## Überblick

Die App erkennt automatisch, wenn sich die Dienstplan-Excel-Datei geändert hat und lädt sie automatisch neu. Zusätzlich gibt es einen manuellen Reload-Button.

## Funktionsweise

### 1. Zeitstempel-Tracking
- Bei jedem Dienstplan-Import wird der Zeitstempel der Excel-Datei gespeichert (`datei_mtime`)
- Dieser wird in der Datenbank in der Tabelle `dienstplaene` gespeichert

### 2. Automatische Prüfung
- **Wann:** Jedes Mal, wenn die Tagesübersicht (Dashboard) geladen wird
- **Wie:** Die App vergleicht den gespeicherten Zeitstempel mit dem aktuellen Zeitstempel der Datei
- **Toleranz:** 1 Sekunde Unterschied wird ignoriert (verhindert Rundungsfehler)

### 3. Automatischer Neu-Import
Wenn eine Änderung erkannt wird:
1. Konsolenausgabe: `🔄 Dienstplan-Datei wurde geändert - Lade neu: [Dateiname]`
2. Alte Einträge werden gelöscht
3. Datei wird neu geparst mit `DienstplanParser`
4. Neue Einträge werden in Datenbank gespeichert
5. Zeitstempel wird aktualisiert
6. Konsolenausgabe: `✅ Dienstplan erfolgreich neu geladen`

### 4. Manueller Reload-Button
- **Position:** Direkt unter dem Dateinamen im grünen Dienstplan-Bereich
- **Aussehen:** Orange Button "🔄 Dienstplan neu laden"
- **Funktion:** 
  - Lädt die Excel-Datei komplett neu ein
  - Zeigt Erfolgs-/Fehlermeldung
  - Aktualisiert Dashboard automatisch

### 5. Visuelle Anzeige
- Grüner Banner im Dashboard: **"🔄 Dienstplan automatisch aktualisiert (Datei wurde geändert)"**
- Zeigt dem Benutzer, dass die Daten aktuell sind
- Orange Reload-Button immer sichtbar bei geladenem Dienstplan

## Implementierte Komponenten

### Database (`db_handler.py`)
- **Migration:** `add_dienstplan_mtime.py` - Fügt `datei_mtime` Feld hinzu
- **Neue Methoden:**
  - `check_dienstplan_datei_geaendert(dienstplan_id)` - Prüft ob Datei geändert wurde
  - `update_dienstplan_mtime(dienstplan_id)` - Aktualisiert gespeicherten Zeitstempel
  - `delete_dienstplan_eintraege(dienstplan_id)` - Löscht Einträge für Neu-Import
- **Erweitert:** `add_dienstplan()` - Speichert jetzt auch `datei_mtime`

### Dashboard Manager (`dashboard.py`)
- **Erweitert:** `get_dienstplan_heute()` - Prüft automatisch auf Änderungen
- **Neu:** `_reimport_dienstplan()` - Führt Neu-Import durch

### GUI (`main_window.py`)
- **Erweitert:** `_create_dienstplan_section()` - Zeigt Aktualisierungs-Banner + Reload-Button
- **Neu:** `_reload_dienstplan_manuell()` - Handler für manuellen Reload-Button

## Nutzung

### Automatisches Neu-Laden
1. Öffne Excel-Datei und ändere Daten (z.B. Krankmeldung hinzufügen)
2. Speichere Excel-Datei (Strg+S)
3. Wechsle zur App und klicke auf "🔄 Aktualisieren" im Dashboard
4. App erkennt Änderung und lädt automatisch neu
5. Grüner Banner zeigt erfolgreiche Aktualisierung

### Manuelles Neu-Laden
1. Gehe zur Tagesübersicht (Dashboard)
2. Scrolle zum Dienstplan-Bereich (grüner Kasten)
3. Klicke auf "🔄 Dienstplan neu laden" (orange Button)
4. Erfolgsmeldung bestätigt Neu-Import
5. Dashboard wird automatisch aktualisiert

## Vorteile

✅ **Automatisch:** Keine manuellen Aktionen nötig  
✅ **Transparent:** Benutzer sieht, wenn Daten aktualisiert wurden  
✅ **Manuell steuerbar:** Reload-Button für sofortiges Neu-Laden  
✅ **Zuverlässig:** Prüfung bei jedem Dashboard-Aufruf  
✅ **OneDrive-kompatibel:** Funktioniert auch mit synchronisierten Dateien  
✅ **Multi-PC:** Änderungen auf einem PC werden auf allen PCs erkannt  
✅ **Fehlersicher:** Validierung und aussagekräftige Fehlermeldungen

## Anwendungsfälle

1. **Krankmeldung hinzugefügt:** Jemand trägt eine Krankmeldung in die Excel-Datei ein → App zeigt aktualisierte Daten
2. **Zeitänderung:** Dienstzeiten werden in Excel angepasst → App übernimmt neue Zeiten
3. **Person hinzugefügt/entfernt:** Excel wird bearbeitet → Änderungen sofort sichtbar
4. **OneDrive-Sync:** Datei wird auf anderem PC geändert und synchronisiert → Lokale App erkennt Änderung
5. **Manuelle Aktualisierung:** User möchte sichergehen, dass Daten aktuell sind → Klick auf Reload-Button

## Technische Details

### Zeitstempel-Vergleich
```python
# Prüfung mit 1 Sekunde Toleranz
aktuelle_mtime = os.path.getmtime(pfad)
return abs(aktuelle_mtime - gespeicherte_mtime) > 1.0
```

### Neu-Import-Prozess
1. Parse Excel-Datei mit `DienstplanParser(pfad).parse()`
2. Lösche alte Einträge: `DELETE FROM dienstplan_eintraege WHERE dienstplan_id = ?`
3. Füge neue Einträge hinzu
4. Update `datei_mtime` in `dienstplaene` Tabelle

### Manueller Reload-Button
```python
reload_btn = GUIBuilder.create_button(
    info_card,
    text="🔄 Dienstplan neu laden",
    command=lambda: self._reload_dienstplan_manuell(dienstplan_data['dienstplan_id']),
    fg_color=["#FFA726", "#EF6C00"],
    hover_color=["#FF9800", "#E65100"],
    width=180,
    height=35
)
```

## Migration

Die Spalte `datei_mtime` wurde mit dem Skript `Database/add_dienstplan_mtime.py` hinzugefügt.

Alle bestehenden Dienstpläne wurden automatisch mit dem aktuellen Zeitstempel ihrer Dateien aktualisiert.

## Fehlerbehebung

**Problem:** "Datei wurde geändert" wird immer angezeigt  
**Lösung:** Prüfen Sie, ob die Datei wirklich existiert und der Pfad korrekt ist

**Problem:** Änderungen werden nicht erkannt  
**Lösung:** 
- Prüfen Sie, ob `datei_mtime` in der Datenbank gespeichert ist
- Speichern Sie die Excel-Datei explizit (Strg+S)
- Bei OneDrive: Warten Sie auf Synchronisation

**Problem:** Fehler beim Neu-Import  
**Lösung:** 
- Prüfen Sie die Konsole auf Fehlermeldungen
- Stellen Sie sicher, dass die Excel-Datei nicht geöffnet/gesperrt ist
- Validieren Sie das Excel-Format (siehe `dienstplan_parser.py`)

**Problem:** Reload-Button funktioniert nicht
**Lösung:**
- Prüfen Sie Fehlermeldung in Dialog
- Stellen Sie sicher, dass Excel-Datei existiert
- Prüfen Sie Konsole auf DetailsFehler
