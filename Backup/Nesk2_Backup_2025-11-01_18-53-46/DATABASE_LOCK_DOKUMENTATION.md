# Datenbank-Lock-System für Multi-PC-Betrieb

## Übersicht

Das **Datenbank-Lock-System** ermöglicht es, NESK2 **gleichzeitig auf mehreren PCs** zu nutzen, während Datenbank-Schreibzugriffe automatisch koordiniert werden.

### ✅ Vorteile

- 🖥️ **App läuft parallel** auf mehreren PCs
- 📊 **Automatische Koordination** von DB-Schreibzugriffen
- ⏳ **Wartefenster** informiert Benutzer über aktuelle Operationen
- 🔒 **Keine Daten-Konflikte** durch SQLite-Lock-Mechanismus
- 🔄 **Automatisches Warten** bis Zugriff möglich ist

### 🚫 Ohne Lock-System

❌ SQLite-Datenbank kann korrupt werden
❌ "Database is locked" Fehler
❌ OneDrive-Sync-Konflikte
❌ Datenverlust möglich

## Funktionsweise

### Ablauf bei DB-Schreibzugriff

```
1. PC 1: Benutzer klickt "Speichern"
2. PC 1: App erwirbt Datenbank-Lock (.db.lock Datei)
3. PC 1: Schreibt Daten in DB
4. PC 1: Gibt Lock frei

--- Parallel auf PC 2 ---

1. PC 2: Benutzer klickt "Speichern" 
2. PC 2: App prüft Lock - besetzt!
3. PC 2: Zeigt Wartefenster: "Warte auf Datenbankzugriff..."
           "PC: W11-262013 | Benutzer: Max
           "Operation: Fahrzeug speichern"
           "Noch ca. 5 Sekunden"
4. PC 2: Wartet automatisch
5. PC 2: Lock wird frei - Zugriff gewährt!
6. PC 2: Schreibt Daten in DB
7. PC 2: Schließt Wartefenster
8. PC 2: Gibt Lock frei
```

### Lock-Datei Struktur

**Datei:** `Database/.db.lock` (JSON-Format, via OneDrive synchronisiert)

```json
{
  "pc_name": "W11-262013",
  "user_name": "DRKairport",
  "timestamp": "2025-11-01T15:30:45.123456",
  "operation": "Fahrzeug speichern"
}
```

### Wartefenster (GUI)

Während des Wartens erscheint automatisch ein Fenster:

```
┌─────────────────────────────────────┐
│     ⏳  Datenbankzugriff            │
│                                     │
│  Warte auf Datenbankzugriff...     │
│                                     │
│  PC: W11-262013 | Max Mustermann   │
│  Operation: Import von Excel       │
│  Noch ca. 8 Sekunden               │
│                                     │
└─────────────────────────────────────┘
```

## Verwendung

### Für Benutzer

**Keine Aktion erforderlich!** Das System arbeitet vollautomatisch.

#### Typische Szenarien

1. **Normaler Betrieb (kein anderer PC aktiv)**
   - Klick auf "Speichern" → sofort gespeichert ✅
   - Kein Wartefenster

2. **Anderer PC speichert gerade**
   - Klick auf "Speichern" → Wartefenster erscheint
   - Wartezeit: 1-30 Sekunden (je nach Operation)
   - Automatisch fortfahren wenn möglich

3. **Lange Wartezeit (>60 Sekunden)**
   - Nach 60 Sekunden: Zugriff wird erzwungen
   - Sicherheits-Timeout verhindert ewiges Warten

### Für Entwickler

#### Lese-Operationen (kein Lock)

```python
# Lesezugriffe verwenden normalen DB Handler
fahrzeuge = self.db.hole_alle_fahrzeuge()
ereignisse = self.db.hole_ereignisse()
```

#### Schreib-Operationen (mit Lock)

```python
# Schreibzugriffe verwenden Locked DB Handler
fahrzeug_data = {...}
self.locked_db.speichere_fahrzeug(fahrzeug_data)
# ↑ Wartet automatisch, zeigt Status-Fenster
```

#### Verfügbare Operationen mit Lock

- `speichere_fahrzeug(data)`
- `loesche_fahrzeug(id)`
- `speichere_ereignis(data)`
- `speichere_mitarbeiter(data)`
- `loesche_mitarbeiter(id)`
- `speichere_drucksache(data)`
- `loesche_drucksache(id)`
- `speichere_fahrzeug_ereignis(data)`
- `importiere_aus_excel(file_path, datentyp)`

## Technische Details

### Komponenten

1. **DatabaseLock** (`Database/app_lock.py`)
   - Verwaltet Lock-Datei
   - Prüft Timeouts
   - Wartet auf Freigabe

2. **LockedDatabaseHandler** (`Database/locked_db_handler.py`)
   - Wrapper um normalen DB Handler
   - Zeigt Wartefenster
   - Ruft Lock automatisch

3. **MainWindow** (`Gui/main_window.py`)
   - Nutzt `locked_db` für Schreibzugriffe
   - Nutzt `db` für Lesezugriffe

### Lock-Parameter

| Parameter | Wert | Beschreibung |
|-----------|------|--------------|
| `lock_timeout` | 30 Sek | Lock automatisch freigeben nach Inaktivität |
| `max_wait_time` | 60 Sek | Maximale Wartezeit, dann erzwingen |
| Lock-Datei | `.db.lock` | JSON-Datei in Database/ |
| Sync | OneDrive | Automatische Synchronisation |

### Ablauf intern

```python
# 1. Lock versuchen zu erwerben
lock.acquire_lock(
    operation="Fahrzeug speichern",
    wait=True,  # Wartet automatisch
    callback=status_callback  # Für GUI-Updates
)

# 2. Während des Wartens: Callback wird aufgerufen
def status_callback(msg, waiting):
    if waiting:
        # Zeige/aktualisiere Wartefenster
        show_status_window(msg)
    else:
        # Schließe Wartefenster
        close_status_window()

# 3. Lock erworben - DB-Operation durchführen
try:
    db.speichere_fahrzeug(data)
finally:
    # 4. Lock immer freigeben
    lock.release_lock()
```

## Sicherheitsaspekte

### ✅ Was schützt das System?

- **SQLite-Corruption**: Lock verhindert gleichzeitige Schreibzugriffe
- **Sync-Konflikte**: OneDrive kann Lock-Datei sicher synchronisieren
- **Race Conditions**: Lock wird atomar geprüft und erstellt
- **Crashes**: Timeout (30 Sek) gibt Lock automatisch frei

### ⚠️ Einschränkungen

- **OneDrive-Sync-Delay**: Lock-Änderungen brauchen 1-5 Sekunden zum Synchronisieren
  - In Tests: Funktioniert zuverlässig
  - Bei langsamer Verbindung: Selten kurze Verzögerung möglich
  
- **Kein Schutz gegen**:
  - Manuelles Löschen der DB-Datei
  - Direkte DB-Manipulation außerhalb der App
  - Netzwerk-Unterbrechung während des Schreibens

## Best Practices

### ✅ DO

- App normal verwenden - System ist automatisch
- Bei Wartefenster: Geduldig warten (dauert meist <10 Sek)
- Große Imports (z.B. Excel) wenn wenig Betrieb
- OneDrive-Sync vor wichtigen Operationen kurz prüfen

### ❌ DON'T

- Lock-Datei manuell löschen (außer bei Problemen)
- App während laufender Operation beenden
- OneDrive während Speichern pausieren
- Datenbank-Datei direkt bearbeiten

## Troubleshooting

### Problem: Wartefenster erscheint, obwohl kein anderer PC aktiv

**Ursache:** App auf anderem PC wurde nicht sauber beendet

**Lösung:**
1. Warte 30 Sekunden (Timeout)
2. ODER: Lösche `Database/.db.lock` manuell
3. Klicke erneut "Speichern"

### Problem: "Timeout - Zugriff erzwungen" Meldung

**Ursache:** Andere Operation dauert >60 Sekunden

**Lösung:**
- Normal - System erzwingt Zugriff nach Timeout
- Bei häufigem Auftreten: Große Operationen außerhalb Stoßzeiten

### Problem: Lock-Datei bleibt nach App-Beendigung

**Ursache:** App-Crash oder erzwungenes Beenden

**Lösung:**
- Timeout (30 Sek) gibt Lock automatisch frei
- Oder manuell löschen: `Database/.db.lock`

### Problem: OneDrive synchronisiert nicht

**Ursache:** OneDrive pausiert oder Netzwerkproblem

**Lösung:**
1. OneDrive-Icon (Taskleiste) prüfen
2. "Synchronisation fortsetzen" klicken
3. Kurz warten, dann erneut versuchen

## Test

### Test-Skript ausführen

```powershell
python test_db_lock.py
```

**Erwartete Ausgabe:**
```
✅ TEST 1: Normale Operation - sofort erfolgreich
✅ TEST 2: Paralleler Zugriff - PC 2 wartet auf PC 1
✅ Beide PCs konnten parallel arbeiten
✅ DB-Zugriffe wurden automatisch koordiniert
```

### Manueller Test (2 PCs)

1. **PC 1:** App starten
2. **PC 2:** App starten (parallel möglich!)
3. **PC 1:** Fahrzeug erstellen und speichern
4. **PC 2:** Gleichzeitig Ereignis erstellen und speichern
5. **Ergebnis:** PC 2 zeigt kurz Wartefenster, dann erfolgreich

## Dateien

### Neue Dateien

- `Database/app_lock.py` - Lock-Verwaltung
- `Database/locked_db_handler.py` - DB-Wrapper mit Lock
- `test_db_lock.py` - Test-Skript
- `DATABASE_LOCK_DOKUMENTATION.md` - Diese Datei

### Geänderte Dateien

- `Main/main.py` - Lock-Initialisierung
- `Gui/main_window.py` - Locked DB Integration

### Lock-Datei (automatisch erstellt)

- `Database/.db.lock` - Temporäre Lock-Datei (wird automatisch gelöscht)

## Migration vom alten System

### Alt: App-Lock (verhindert parallel start)

```python
# Alte Version
check_app_lock()  # Blockiert App-Start wenn schon läuft
→ ❌ App kann nur auf einem PC laufen
```

### Neu: DB-Lock (koordiniert nur Schreibzugriffe)

```python
# Neue Version
app.setup_db_lock()  # App kann parallel laufen
self.locked_db.speichere_fahrzeug(data)  # Wartet automatisch
→ ✅ App läuft parallel, DB-Zugriffe koordiniert
```

### Unterschiede

| Aspekt | Alt (App-Lock) | Neu (DB-Lock) |
|--------|----------------|---------------|
| Parallel-Start | ❌ Verboten | ✅ Erlaubt |
| Warnung beim Start | ✅ Ja | ❌ Nein |
| Lesen möglich | ❌ Blockiert | ✅ Immer möglich |
| Schreiben möglich | ❌ Blockiert | ✅ Mit Wartezeit |
| Lock-Dauer | Ganze App-Laufzeit | Nur während Schreibvorgang |
| Benutzer-Erfahrung | Frustrierend | Flüssig |

## Zusammenfassung

**Das neue System ermöglicht:**

✅ Mehrere Benutzer können gleichzeitig mit der App arbeiten
✅ Lesen ist immer sofort möglich
✅ Schreiben wird automatisch koordiniert
✅ Benutzer wird über Wartezeiten informiert
✅ Keine Daten-Konflikte mehr
✅ Einfach und transparent

**Keine Benutzer-Aktion erforderlich - alles automatisch!** 🎉
