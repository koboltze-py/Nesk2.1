# 🚨 Code 19 Funktion - Dokumentation

## Übersicht

Die **Code 19 Funktion** ermöglicht die Verwaltung der Code 19-Liste (PRM-Service) direkt aus NESK2.

### 📍 Zugriff

1. App starten
2. **Tagesübersicht** aktivieren (🏠-Button)
3. **🚨 19er** Button in der Sidebar klicken

## Funktionen

### 1️⃣ Code 19 öffnen (📊)

**Was macht es:**
- Öffnet die Excel-Datei `Code 19.xlsx` in Excel
- Ermöglicht Bearbeitung der Code 19-Liste

**Verwendung:**
1. Klick auf "📊 Excel öffnen" Button
2. Excel-Datei wird geöffnet
3. Liste bearbeiten und speichern

**Pfad:** 
```
C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\
Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\
00_CODE 19\Code 19.xlsx
```

### 2️⃣ Code 19 verschicken (📧)

**Was macht es:**
- Erstellt automatisch eine Outlook-Mail
- Mit vorausgefülltem Betreff, Text und Empfängern
- Hängt `Code 19.xlsx` automatisch an
- **NEU:** Kalender-Widget zur Datumsauswahl!

**Verwendung:**

1. Klick auf "📧 Mail erstellen" Button
2. **Kalender-Dialog erscheint:**
   
   ```
   ┌─────────────────────────────────────────┐
   │    📧 Code 19 Mail erstellen            │
   │                                         │
   │  Wählen Sie den Zeitraum:              │
   │                                         │
   │  Von Datum:        Bis Datum:          │
   │  ┌──────────┐      ┌──────────┐        │
   │  │ Oktober  │      │ Oktober  │        │
   │  │  2025    │      │  2025    │        │
   │  │          │      │          │        │
   │  │ 15 16 17 │      │ 22 23 24 │        │
   │  │ 18 19 20 │      │ 25 26 27 │        │
   │  │ 21 22 23 │      │ 28 29 30 │        │
   │  └──────────┘      └──────────┘        │
   │                                         │
   │  📎 Anhang: Code 19.xlsx               │
   │  📧 An: hildegard.eichler@...          │
   │  📋 CC: erste-hilfe-station...         │
   │                                         │
   │  [Abbrechen]  [📧 Mail erstellen]      │
   └─────────────────────────────────────────┘
   ```

3. **Datum wählen:**
   - **Von-Datum:** Klick auf gewünschtes Datum im linken Kalender
   - **Bis-Datum:** Klick auf gewünschtes Datum im rechten Kalender
   - Standardwert: Letzte 7 Tage bis heute

4. **Mail erstellen:** Klick auf "📧 Mail erstellen"

5. **Outlook-Mail wird geöffnet:**
   - **Betreff:** "Code 19-Liste vom [Von] bis [Bis]"
   - **An:** hildegard.eichler@koeln-bonn-airport.de
   - **CC:** erste-hilfe-station-flughafen@drk-koeln.de; flughafen@drk-koeln.de
   - **Anhang:** Code 19.xlsx
   - **Text:** Vorausgefüllter Text mit PRM-Service Signatur

6. **Mail prüfen und absenden**

## Technische Details

### Python-Konvertierung

Der ursprüngliche VBS-Code (`Code19_Mail.vbs`) wurde in Python umgeschrieben:

**Vorteile:**
- ✅ Modernes Kalender-Widget (tkcalendar)
- ✅ Bessere Fehlerbehandlung
- ✅ Integration in NESK2
- ✅ Keine externe VBS-Datei nötig

**Datei:** `Function/code19_mail.py`

### Kalender-Widget

**Bibliothek:** `tkcalendar`
- Deutsche Lokalisierung (de_DE)
- Format: TT.MM.JJJJ
- Farbschema: DRK-Blau/Rot

**Features:**
- Mausklick zum Datum wählen
- Monats-Navigation
- Wochenenden hervorgehoben
- Validierung (Von < Bis)

### Mail-Erstellung

**Technologie:** COM-Interface (win32com)
- Verbindung zu Outlook
- Erstellt Mail-Objekt (olMailItem)
- Lädt automatisch Outlook-Signatur
- Fügt HTML-formatierten Body hinzu
- Hängt Excel-Datei an

### Mail-Inhalt (Template)

```html
Sehr geehrte Frau Eichler,

anbei die Code 19-Liste vom [Von-Datum] bis [Bis-Datum].

Mit freundlichen Grüßen
Ihr Team vom PRM-Service

────────────────────────────

Am Köln-Bonn-Airport
Kennedystraße
51147 Köln
Telefon: +49 2203 40 – 2323
E-Mail: flughafen@drk-koeln.de
```

## Verwendungsbeispiele

### Beispiel 1: Wöchentliche Liste

1. **Montag morgen:** Code 19-Liste für letzte Woche verschicken
2. Klick auf "📧 Mail erstellen"
3. Von: Letzten Montag auswählen
4. Bis: Letzten Sonntag auswählen
5. Mail erstellen und absenden

### Beispiel 2: Liste bearbeiten

1. Code 19 Einträge erfassen während der Woche
2. Klick auf "📊 Excel öffnen"
3. Neue Zeilen in Excel hinzufügen
4. Speichern und schließen
5. Am Ende der Woche mit "📧 Mail erstellen" verschicken

### Beispiel 3: Monatsliste

1. Monatsbericht erstellen
2. Klick auf "📧 Mail erstellen"
3. Von: 1. des Monats
4. Bis: Letzter Tag des Monats
5. Mail erstellen

## Fehlerbehebung

### Problem: Excel-Datei nicht gefunden

**Fehlermeldung:** "Code 19 Datei nicht gefunden"

**Lösung:**
1. Prüfe ob Pfad existiert:
   ```
   C:\...\00_CODE 19\Code 19.xlsx
   ```
2. Prüfe OneDrive-Synchronisation
3. Prüfe Dateiberechtigungen

### Problem: Outlook startet nicht

**Fehlermeldung:** "Fehler beim Öffnen des Mail-Dialogs"

**Lösung:**
1. Outlook manuell starten
2. OneDrive-Anmeldung prüfen
3. Win32com neu installieren:
   ```powershell
   pip install --upgrade pywin32
   ```

### Problem: Datum-Validierung fehlgeschlagen

**Fehlermeldung:** "'Von'-Datum darf nicht nach 'Bis'-Datum liegen"

**Lösung:**
- Von-Datum muss vor oder gleich Bis-Datum sein
- Beide Daten im Kalender neu auswählen

### Problem: Anhang fehlt in Mail

**Ursache:** Excel-Datei nicht gefunden oder Zugriff verweigert

**Lösung:**
1. Excel-Datei schließen (falls geöffnet)
2. OneDrive-Sync abwarten
3. Erneut versuchen

## Best Practices

### ✅ DO

- Excel-Datei **vor** Mail-Versand aktualisieren
- Datum im Kalender **genau auswählen**
- Mail **vor Versand prüfen** (Outlook zeigt Vorschau)
- Excel nach Bearbeitung **schließen**

### ❌ DON'T

- Excel nicht während Mail-Erstellung **geöffnet lassen**
- Datum nicht manuell eingeben (Kalender verwenden!)
- Mail nicht sofort absenden (erst prüfen!)
- Excel-Datei nicht **direkt im OneDrive-Ordner löschen**

## Vergleich: VBS vs. Python

| Aspekt | VBS (alt) | Python (neu) |
|--------|-----------|--------------|
| Datum-Eingabe | InputBox (Text) | Kalender-Widget |
| Validierung | Manuell tippen | Visuell auswählen |
| Fehlerbehandlung | Basis | Erweitert |
| GUI | Einfach | Modern (CTk) |
| Integration | Extern | In NESK2 |
| Benutzer-Erfahrung | ⭐⭐ | ⭐⭐⭐⭐⭐ |

## Dateistruktur

```
Nesk2/
├── Function/
│   └── code19_mail.py           # Python-Mail-Script
├── Gui/
│   └── main_window.py            # 19er-Button + Integration
└── 00_CODE 19/ (OneDrive)
    ├── Code 19.xlsx              # Excel-Liste
    └── Code19_Mail.vbs           # Alt (nicht mehr benötigt)
```

## Changelog

### Version 2.0 (Python)
- ✅ VBS zu Python konvertiert
- ✅ Kalender-Widget hinzugefügt (tkcalendar)
- ✅ Integration in NESK2 Sidebar
- ✅ Moderne 2-Kachel-Ansicht
- ✅ Erweiterte Fehlerbehandlung
- ✅ Deutsche Lokalisierung

### Version 1.0 (VBS)
- ⚠️ Manuelle Datumseingabe (InputBox)
- ⚠️ Externe VBS-Datei
- ⚠️ Keine GUI-Integration

## Support

Bei Problemen:
1. Prüfe diese Dokumentation
2. Prüfe Fehlermeldungen
3. Prüfe OneDrive-Status
4. Prüfe Outlook-Status

## Zusammenfassung

Die neue **Code 19 Funktion** bietet:

✅ **Einfacher Zugriff** via Sidebar
✅ **Visueller Kalender** statt Texteingabe
✅ **Automatische Mail-Erstellung** mit Vorausfüllung
✅ **Integration in NESK2** - keine externen Scripts
✅ **Moderne Benutzeroberfläche** mit 2 Kacheln
✅ **Fehlerbehandlung** und Validierung

**Perfekt für:** Regelmäßiger Versand der Code 19-Liste an den Airport!
