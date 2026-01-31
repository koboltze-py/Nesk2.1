"""
Beispiel: So wird das Datenbank-Lock-System in der Praxis verwendet
"""

# ============================================================
# BEISPIEL 1: Fahrzeug speichern (mit automatischem Lock)
# ============================================================

def speichere_fahrzeug_beispiel():
    """
    In main_window.py - wenn Benutzer auf "Speichern" klickt
    """
    
    # Fahrzeug-Daten sammeln
    fahrzeug_data = {
        'rufname': 'KTW 1',
        'typ': 'KTW',
        'status': 'Verfügbar',
        'notizen': 'Neu eingetroffen'
    }
    
    # Mit locked_db speichern - wartet automatisch wenn nötig!
    try:
        self.locked_db.speichere_fahrzeug(fahrzeug_data)
        # ↑ Falls anderer PC gerade speichert:
        #   - Wartefenster erscheint automatisch
        #   - Zeigt: "PC: XYZ | Operation: Import läuft | Noch 5 Sek"
        #   - Wartet automatisch
        #   - Speichert sobald möglich
        #   - Schließt Wartefenster
        
        messagebox.showinfo("Erfolg", "Fahrzeug gespeichert!")
    
    except Exception as e:
        messagebox.showerror("Fehler", f"Speichern fehlgeschlagen: {e}")


# ============================================================
# BEISPIEL 2: Fahrzeuge anzeigen (kein Lock nötig)
# ============================================================

def lade_fahrzeuge_beispiel():
    """
    Lesezugriffe brauchen KEINEN Lock - verwende normalen db Handler
    """
    
    # Direkt lesen ohne Lock
    fahrzeuge = self.db.hole_alle_fahrzeuge()
    # ↑ Kein Warten, kein Wartefenster - sofort verfügbar!
    
    # In GUI anzeigen
    for fz in fahrzeuge:
        print(f"{fz['rufname']}: {fz['status']}")


# ============================================================
# BEISPIEL 3: Parallele Nutzung (2 PCs)
# ============================================================

"""
Szenario: Zwei Benutzer arbeiten gleichzeitig

PC 1 (Max):
  10:00:00 - App starten ✅
  10:01:00 - Fahrzeuge ansehen ✅ (Lesen - kein Lock)
  10:02:00 - Ereignis erstellen ✅ (Schreiben - Lock erworben)
  10:02:05 - Ereignis speichern... (Lock gehalten)
  10:02:08 - Gespeichert! (Lock freigegeben)

PC 2 (Lisa) - PARALLEL:
  10:00:30 - App starten ✅ (parallel möglich!)
  10:01:30 - Mitarbeiter ansehen ✅ (Lesen - kein Lock)
  10:02:06 - Fahrzeug speichern...
             ⏳ Wartefenster: "Warte auf DB..."
             "PC: MAX-PC | Operation: Ereignis speichern"
             "Noch ca. 2 Sekunden"
  10:02:08 - Lock frei! Fahrzeug gespeichert! ✅


Ergebnis:
  ✅ Beide Apps laufen parallel
  ✅ Beide können gleichzeitig lesen
  ✅ Schreibzugriffe werden koordiniert
  ✅ Lisa wartet nur 2 Sekunden
  ✅ Keine Daten-Konflikte!
"""


# ============================================================
# BEISPIEL 4: Excel-Import (lange Operation)
# ============================================================

def excel_import_beispiel():
    """
    Große Operation - andere PCs warten automatisch
    """
    
    file_path = r"C:\Daten\mitarbeiter.xlsx"
    
    try:
        # Import mit Lock - kann länger dauern
        self.locked_db.importiere_aus_excel(file_path, "Mitarbeiter")
        # ↑ Lock-Datei wird erstellt mit:
        #   "operation": "Mitarbeiter importieren"
        #   Andere PCs sehen diese Info im Wartefenster!
        
        messagebox.showinfo("Erfolg", "Import abgeschlossen!")
    
    except Exception as e:
        messagebox.showerror("Fehler", f"Import fehlgeschlagen: {e}")


# ============================================================
# VERGLEICH: Alt vs. Neu
# ============================================================

"""
ALTES SYSTEM (App-Lock):
  PC 1: App starten ✅
  PC 2: App starten ❌ BLOCKIERT!
        "App wird bereits auf PC 1 verwendet"
        "Möchten Sie trotzdem starten?" 
        → Manuell entscheiden, Risiko!

NEUES SYSTEM (DB-Lock):
  PC 1: App starten ✅
  PC 2: App starten ✅ Parallel möglich!
  
  PC 1: Fahrzeug speichern ✅ (Lock)
  PC 2: Ereignis speichern... ⏳ Wartet 2 Sek ✅
  
  → Automatisch, sicher, benutzerfreundlich!
"""


# ============================================================
# WAS PASSIERT INTERN?
# ============================================================

"""
1. Benutzer klickt "Speichern"
   ↓
2. self.locked_db.speichere_fahrzeug(data)
   ↓
3. LockedDatabaseHandler._execute_with_lock()
   ↓
4. DatabaseLock.acquire_lock()
   ↓
5. Prüft ob .db.lock Datei existiert
   
   FALL A: Keine Lock-Datei
     → Erstelle Lock-Datei
     → Führe DB-Operation aus
     → Lösche Lock-Datei
     → Fertig! ✅
   
   FALL B: Lock-Datei existiert (anderer PC)
     → Zeige Wartefenster
     → Warte 1 Sekunde
     → Prüfe erneut
     → Wiederhole bis Lock frei
     → Erstelle eigene Lock-Datei
     → Führe DB-Operation aus
     → Lösche Lock-Datei
     → Schließe Wartefenster
     → Fertig! ✅
   
   FALL C: Lock-Datei von diesem PC
     → Erneuere Timestamp
     → Führe DB-Operation aus
     → Fertig! ✅
"""


# ============================================================
# ENTWICKLER-HINWEISE
# ============================================================

"""
✅ FÜR LESEN verwende:
   self.db.hole_alle_fahrzeuge()
   self.db.hole_ereignisse()
   → Kein Lock, sofort verfügbar

✅ FÜR SCHREIBEN verwende:
   self.locked_db.speichere_fahrzeug(data)
   self.locked_db.speichere_ereignis(data)
   → Mit Lock, wartet automatisch

❌ NICHT MISCHEN:
   self.db.speichere_fahrzeug(data)  # Falsch!
   → Umgehe Lock-System, gefährlich!

✅ NEUE METHODEN HINZUFÜGEN:
   In locked_db_handler.py:
   
   def meine_neue_schreib_operation(self, data):
       return self._execute_with_lock(
           "Beschreibung für Benutzer",
           self.db.meine_db_funktion,
           data
       )
"""
