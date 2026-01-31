# Nesk2 - Notfall-Einsatz-System Köln

Ein umfassendes Verwaltungssystem für die DRK Erste-Hilfe-Station am Flughafen Köln.

## Features

### 🏠 Tagesübersicht (Dashboard)
- Echtzeit-Übersicht über alle Fahrzeuge
- Anzeige der Mitarbeiter im Dienst
- Offene und erledigte Ereignisse
- Tagesstatistiken
- Wochenrückblick (letzte 7 Tage)
- 2-Wochen-Ansicht für Ereignisse

### 📋 Ereignisverwaltung
- Neue Ereignisse erstellen
- Kategorisierung (allgemein, fahrzeug, personal, technik, medizinisch)
- Prioritäten (niedrig, normal, hoch)
- Als erledigt markieren
- Wiedereröffnen von erledigten Ereignissen
- Löschen mit Archivierung

### 🚗 Fahrzeugverwaltung
- Fahrzeuge hinzufügen (RTW, KTW, NEF, Sonstige)
- Status ändern (verfügbar, im_einsatz, wartung)
- Wartungsplanung
- Übersicht aller Fahrzeuge

### 👥 Mitarbeiterverwaltung
- Mitarbeiter hinzufügen
- Dienst starten/beenden
- Übersicht Mitarbeiter im Dienst
- Positionen (Rettungssanitäter, Notfallsanitäter, etc.)

### 📦 Archiv
- Gelöschte Ereignisse einsehen
- Archivierte Vorgänge durchsuchen
- Vollständige Historie

## Technologie

- **GUI Framework**: CustomTkinter (modernes Design)
- **Datenbank**: SQLite (keine Installation nötig)
- **Python Version**: 3.13
- **Keine Admin-Rechte erforderlich**

## Installation

### 1. CustomTkinter installieren

```powershell
pip install customtkinter
```

### 2. Anwendung starten

```powershell
python Main/main.py
```

## Projektstruktur

```
Nesk2/
├── Database/
│   ├── db_handler.py      # SQLite-Datenbank-Handler
│   └── nesk.db            # SQLite-Datenbankdatei (wird automatisch erstellt)
├── Function/
│   ├── dashboard.py       # Dashboard-Logik
│   ├── archiv.py          # Archiv-Funktion
│   ├── function1.py       # [Legacy]
│   └── function2.py       # [Legacy]
├── Gui/
│   ├── main_window.py     # Hauptfenster mit Sidebar-Navigation
│   ├── gui_builder.py     # Widget-Helper
│   └── BUILDER_ANLEITUNG.md
├── Json/
│   └── config.json        # Konfiguration
└── Main/
    └── main.py            # Einstiegspunkt
```

## Bedienung

### Tagesübersicht

1. **Dashboard aktualisieren**: Klick auf "🔄 Aktualisieren"
2. **Neues Ereignis**: Klick auf "➕ Neues Ereignis"
3. **Wochenansicht**: Klick auf "📅 Wochenansicht"

### Ereignisse erstellen

1. Navigation → "📋 Ereignisse"
2. Klick auf "➕ Neues Ereignis"
3. Titel eingeben *
4. Kategorie wählen *
5. Priorität festlegen *
6. Optional: Beschreibung hinzufügen
7. "Erstellen" klicken

### Ereignisse verwalten

**Als erledigt markieren:**
1. Ereignis-ID notieren
2. "✓ Als erledigt markieren" klicken
3. ID eingeben

**Wiedereröffnen:**
1. "↩️ Wiedereröffnen" klicken
2. Ereignis-ID eingeben

**Löschen:**
1. "🗑️ Löschen" klicken
2. Ereignis-ID eingeben
3. Bestätigen

### Fahrzeuge verwalten

1. Navigation → "🚗 Fahrzeuge"
2. **Neues Fahrzeug**: "➕ Fahrzeug hinzufügen"
   - Kennzeichen (z.B. K-DRK 1234)
   - Typ (RTW, KTW, NEF, Sonstige)
   - Optional: Notizen
3. **Status ändern**: "🔄 Status ändern"
   - Fahrzeug-ID eingeben
   - Neuen Status wählen (verfuegbar, im_einsatz, wartung)

### Mitarbeiter verwalten

1. Navigation → "👥 Mitarbeiter"
2. **Neuen Mitarbeiter**: "➕ Mitarbeiter hinzufügen"
   - Vorname *
   - Nachname *
   - Position *
   - Optional: Kontakt
3. **Dienst starten**: "▶️ Dienst starten"
   - Mitarbeiter-ID eingeben
4. **Dienst beenden**: "⏹️ Dienst beenden"
   - Mitarbeiter-ID eingeben

### Archiv

1. Navigation → "📦 Archiv"
2. Zeigt alle gelöschten und archivierten Ereignisse
3. Mit vollständiger Historie

## Datenbank

### Tabellen

**fahrzeuge**
- id, kennzeichen, typ, status, letzte_wartung, naechste_wartung, notizen

**mitarbeiter**
- id, name, vorname, position, kontakt, im_dienst, dienst_start, dienst_ende

**ereignisse**
- id, titel, beschreibung, kategorie, prioritaet, status, fahrzeug_id, mitarbeiter_id, erstellt_am, erledigt_am, geloescht

**tagesberichte**
- id, datum, bericht, wetter, besonderheiten

### Datenbankzugriff

```python
from Database.db_handler import DatabaseHandler

db = DatabaseHandler()

# Fahrzeug hinzufügen
fz_id = db.add_fahrzeug("K-DRK 1234", "RTW")

# Ereignis erstellen
ereignis_id = db.add_ereignis(
    "Wartung fällig",
    "fahrzeug",
    prioritaet="hoch",
    fahrzeug_id=fz_id
)

# Ereignisse abrufen
ereignisse = db.get_offene_ereignisse()
```

## Erweiterung

### Neue Funktion hinzufügen

1. Erstellen Sie `Function/meine_funktion.py`:
```python
def execute_meine_funktion():
    # Ihre Logik
    return "Ergebnis"
```

2. In `Gui/main_window.py` Navigation erweitern:
```python
nav_items = [
    # ... bestehende Items
    ("📌 Meine Funktion", self.show_meine_funktion),
]
```

3. Ansicht-Methode hinzufügen:
```python
def show_meine_funktion(self):
    self.clear_main_area()
    # GUI erstellen
```

## Tastenkürzel

*Aktuell keine Tastenkürzel implementiert*

## Bekannte Einschränkungen

- Wochenansicht zeigt maximal 14 Tage Ereignisse
- Archiv speichert gelöschte Ereignisse permanent
- Keine Benutzer-Authentifizierung

## Support

Organisation: DRK Köln e.V.
Standort: Erste-Hilfe-Station Flughafen Köln
Version: 2.0.0

## Changelog

### v2.0.0 (Aktuell)
- ✅ SQLite-Datenbank statt JSON
- ✅ Sidebar-Navigation statt Tabs
- ✅ Dashboard mit Tagesübersicht
- ✅ Ereignisverwaltung komplett
- ✅ Fahrzeugverwaltung
- ✅ Mitarbeiterverwaltung mit Dienstzeiten
- ✅ Archivfunktion
- ✅ Wochenrückblick
- ✅ Dialog-basierte Eingabeformulare

### v1.0.0
- Basis-Implementierung mit PySide6
- JSON-Datenbank
- Tab-Navigation
