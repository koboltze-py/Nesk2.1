# 🧪 Test-Anleitung für Datenbank-Lock-System

## Schnelltest (1 PC)

### Test 1: Normales Speichern
1. App starten: `python Main/main.py`
2. Fahrzeug erstellen und speichern
3. **Erwartet:** Sofort gespeichert, kein Wartefenster ✅

### Test 2: Lock-Mechanismus testen
```powershell
python test_db_lock.py
```

**Erwartete Ausgabe:**
```
✅ TEST 1: Normale Operation - sofort erfolgreich
✅ TEST 2: Paralleler Zugriff - PC 2 wartet auf PC 1
✅ Beide PCs konnten parallel arbeiten
```

## Multi-PC Test (benötigt 2 PCs im gleichen Netzwerk)

### Vorbereitung
- Beide PCs müssen Zugriff auf **dasselbe OneDrive** haben
- Pfad: `...Nesk\Nesk2\Database\nesk.db` muss auf beiden PCs gleich sein
- OneDrive-Synchronisation muss aktiv sein

### Test-Ablauf

#### PC 1 (z.B. Büro-PC):
1. App starten: `python Main/main.py`
2. Warte auf Ausgabe: `✅ Datenbank-Lock-System aktiviert`
3. Im Dashboard: Klicke auf "Fahrzeuge"
4. Erstelle neues Fahrzeug (noch nicht speichern)

#### PC 2 (z.B. Laptop):
1. App starten: `python Main/main.py` (parallel möglich!)
2. App sollte **ohne Warnung** starten ✅
3. Dashboard sollte sichtbar sein ✅

#### Jetzt: Gleichzeitiges Speichern testen

**PC 1:**
1. Klicke "Speichern" für das Fahrzeug
2. Warte 10 Sekunden (simuliere lange Operation)

**PC 2 (während PC 1 noch speichert):**
1. Erstelle ein Ereignis
2. Klicke "Speichern"
3. **Erwartet:** Wartefenster erscheint! ⏳
   ```
   ⏳ Warte auf Datenbankzugriff...
   
   PC: [PC1-NAME] | [Benutzer]
   Operation: Fahrzeug speichern
   Noch ca. X Sekunden
   ```
4. Nach ~10 Sekunden: Wartefenster schließt sich ✅
5. Ereignis wird gespeichert ✅

## Was testen?

### ✅ Erfolgskriterien:

1. **Paralleler Start**
   - [ ] Beide Apps starten ohne Warnung
   - [ ] Keine "App bereits in Verwendung" Meldung

2. **Lesen ist immer möglich**
   - [ ] PC 1 kann Fahrzeuge ansehen während PC 2 speichert
   - [ ] PC 2 kann Ereignisse ansehen während PC 1 speichert

3. **Schreiben wird koordiniert**
   - [ ] Wartefenster erscheint bei gleichzeitigem Speichern
   - [ ] Wartefenster zeigt korrekten PC-Namen
   - [ ] Wartefenster zeigt Operation
   - [ ] Wartefenster zeigt verbleibende Zeit

4. **Automatische Freigabe**
   - [ ] Nach Speichern: Lock wird freigegeben
   - [ ] Anderer PC bekommt sofort Zugriff
   - [ ] Keine manuellen Eingriffe nötig

5. **Lock-Datei**
   - [ ] `Database/.db.lock` wird beim Speichern erstellt
   - [ ] Lock-Datei wird nach Speichern gelöscht
   - [ ] Lock-Datei enthält korrekten PC-Namen (JSON öffnen)

## Problembehandlung während Test

### Problem: Wartefenster bleibt stehen
**Ursache:** Andere App wurde nicht sauber beendet
**Lösung:**
1. Warte 30 Sekunden (Timeout)
2. Oder lösche `Database/.db.lock` manuell
3. Versuche erneut zu speichern

### Problem: Lock-Datei synchronisiert nicht
**Ursache:** OneDrive zu langsam oder pausiert
**Lösung:**
1. OneDrive-Icon in Taskleiste prüfen
2. "Synchronisation fortsetzen" klicken
3. 5-10 Sekunden warten
4. Erneut testen

### Problem: Wartefenster erscheint nicht (GUI)
**Hinweis:** Im Test-Skript (`test_db_lock.py`) gibt es KEIN GUI-Fenster!
- Test-Skript zeigt nur Text-Ausgabe
- In der echten App erscheint das Wartefenster

## Erweiterter Test: Timeout-Funktion

### Test: Lock-Timeout nach 30 Sekunden
1. **PC 1:** Starte App, beginne zu speichern
2. **PC 1:** Beende App mit Task-Manager (Prozess killen)
3. **PC 2:** Versuche zu speichern
4. **Erwartet:** Nach 30 Sekunden wird Lock automatisch übernommen ✅

## Performance-Test

### Test: Viele schnelle Operationen
```python
# In Python-Konsole:
for i in range(10):
    app.locked_db.speichere_ereignis({
        'titel': f'Test {i}',
        'kategorie': 'Test',
        'beschreibung': 'Performance-Test'
    })
```

**Erwartet:**
- Alle 10 Ereignisse werden gespeichert ✅
- Kein Wartefenster (gleicher PC) ✅
- Keine Fehler ✅

## Dokumentation prüfen

### Dateien durchlesen:
- [ ] `DATABASE_LOCK_DOKUMENTATION.md` - Vollständige Doku
- [ ] `BEISPIELE_DB_LOCK.py` - Code-Beispiele
- [ ] `AENDERUNGEN_DB_LOCK.md` - Änderungs-Übersicht

### Verständnis prüfen:
- [ ] Verstehe ich den Unterschied App-Lock vs. DB-Lock?
- [ ] Weiß ich wann `db` und wann `locked_db` verwenden?
- [ ] Kann ich erklären was die Lock-Datei macht?

## Checkliste: System ist einsatzbereit

- [ ] Test-Skript läuft erfolgreich durch
- [ ] App startet ohne Fehler
- [ ] Paralleler Start auf 2 PCs funktioniert
- [ ] Wartefenster erscheint bei gleichzeitigem Speichern
- [ ] Lock wird automatisch freigegeben
- [ ] Timeout funktioniert (30 Sek)
- [ ] OneDrive synchronisiert Lock-Datei
- [ ] Dokumentation gelesen und verstanden

## 🎉 Erfolg!

Wenn alle Tests bestanden wurden:
✅ System ist einsatzbereit für Produktiv-Betrieb!
✅ Mehrere Benutzer können parallel arbeiten!
✅ Datenbank ist geschützt vor Konflikten!

## Bei Problemen

1. Prüfe `Database/.db.lock` - existiert die Datei?
2. Prüfe OneDrive-Synchronisation
3. Prüfe Konsolen-Ausgabe auf Fehler
4. Siehe `DATABASE_LOCK_DOKUMENTATION.md` → Troubleshooting

## Feedback

Bitte dokumentiere:
- Wie lange dauern typische Wartezeiten?
- Tritt das Wartefenster häufig auf?
- Gibt es Probleme mit OneDrive-Sync?
- Sind Timeout-Werte (30/60 Sek) passend?

Diese Infos helfen bei der Optimierung! 📊
