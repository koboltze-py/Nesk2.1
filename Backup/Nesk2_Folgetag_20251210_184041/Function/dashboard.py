"""
Dashboard-Funktion: Tagesübersicht
Zeigt Fahrzeuge, Mitarbeiter im Dienst und Ereignisse an
"""
from pathlib import Path
from datetime import datetime, timedelta
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from Database.db_handler import DatabaseHandler


class DashboardManager:
    """Verwaltet das Dashboard und alle Tagesübersicht-Funktionen"""
    
    def __init__(self):
        self.db = DatabaseHandler()
        self.aktiver_dienstplan_file = Path(__file__).parent.parent / 'Json' / 'aktiver_dienstplan.json'
    
    def _get_aktiver_dienstplan_id(self) -> int:
        """Gibt die ID des aktiven Dienstplans zurück oder None"""
        import json
        try:
            if self.aktiver_dienstplan_file.exists():
                with open(self.aktiver_dienstplan_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('dienstplan_id')
        except Exception as e:
            print(f"⚠️ Fehler beim Laden des aktiven Dienstplans: {e}")
        return None
    
    def set_aktiver_dienstplan(self, dienstplan_id: int):
        """Setzt den aktiven Dienstplan"""
        import json
        try:
            self.aktiver_dienstplan_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.aktiver_dienstplan_file, 'w', encoding='utf-8') as f:
                json.dump({'dienstplan_id': dienstplan_id}, f)
            print(f"✅ Aktiver Dienstplan gesetzt: ID {dienstplan_id}")
        except Exception as e:
            print(f"⚠️ Fehler beim Setzen des aktiven Dienstplans: {e}")
    
    def _clear_aktiver_dienstplan(self):
        """Löscht die Markierung des aktiven Dienstplans"""
        try:
            if self.aktiver_dienstplan_file.exists():
                self.aktiver_dienstplan_file.unlink()
        except Exception as e:
            print(f"⚠️ Fehler beim Löschen des aktiven Dienstplans: {e}")
    
    def get_dashboard_data(self) -> dict:
        """
        Sammelt alle Daten für das Dashboard
        
        Returns:
            Dict mit allen Dashboard-Daten
        """
        return {
            'fahrzeuge': self.get_fahrzeuge_uebersicht(),
            'mitarbeiter': self.get_mitarbeiter_uebersicht(),
            'dienstplan': self.get_dienstplan_heute(),
            'ereignisse_offen': self.get_offene_ereignisse(),
            'ereignisse_heute': self.get_ereignisse_heute(),
            'statistik': self.get_tagesstatistik()
        }
    
    def get_fahrzeuge_uebersicht(self) -> dict:
        """Gibt Übersicht über alle Fahrzeuge nach Kategorie und Status"""
        alle_fahrzeuge = self.db.get_all_fahrzeuge()
        
        # Nach Status gruppieren
        fahrbereit = [f for f in alle_fahrzeuge if f['status'] == 'fahrbereit']
        werkstatt = [f for f in alle_fahrzeuge if f['status'] == 'werkstatt']
        wartung = [f for f in alle_fahrzeuge if f['status'] == 'wartung']
        defekt = [f for f in alle_fahrzeuge if f['status'] == 'defekt']
        
        # Nach Kategorie gruppieren
        bulmor = [f for f in alle_fahrzeuge if f['kategorie'] == 'bulmor']
        einsatz = [f for f in alle_fahrzeuge if f['kategorie'] == 'einsatz']
        
        return {
            'gesamt': len(alle_fahrzeuge),
            'fahrbereit': len(fahrbereit),
            'werkstatt': len(werkstatt),
            'wartung': len(wartung),
            'defekt': len(defekt),
            'bulmor': len(bulmor),
            'einsatz': len(einsatz),
            'liste': alle_fahrzeuge,
            'bulmor_liste': bulmor,
            'einsatz_liste': einsatz
        }
    
    def get_mitarbeiter_uebersicht(self) -> dict:
        """Gibt Übersicht über Mitarbeiter"""
        alle_mitarbeiter = self.db.get_all_mitarbeiter()
        im_dienst = self.db.get_mitarbeiter_im_dienst()
        
        return {
            'gesamt': len(alle_mitarbeiter),
            'im_dienst': len(im_dienst),
            'liste_dienst': im_dienst,
            'liste_alle': alle_mitarbeiter
        }
    
    def get_offene_ereignisse(self) -> list:
        """Gibt alle offenen Ereignisse zurück"""
        return self.db.get_offene_ereignisse()
    
    def get_ereignisse_heute(self) -> list:
        """Gibt Ereignisse von heute zurück"""
        ereignisse = self.db.get_ereignisse_zeitraum(tage_zurueck=1)
        heute = datetime.now().date()
        
        ereignisse_heute = []
        for e in ereignisse:
            erstellt = datetime.fromisoformat(e['erstellt_am']).date()
            if erstellt == heute:
                ereignisse_heute.append(e)
        
        return ereignisse_heute
    
    def get_ereignisse_woche(self, wochen_zurueck: int = 0) -> list:
        """
        Gibt Ereignisse einer bestimmten Woche zurück
        
        Args:
            wochen_zurueck: Anzahl der Wochen zurück (0 = aktuelle Woche)
        """
        tage_zurueck = 7 * (wochen_zurueck + 1)
        return self.db.get_ereignisse_zeitraum(tage_zurueck=tage_zurueck)
    
    def get_tagesstatistik(self) -> dict:
        """Berechnet Statistiken für heute"""
        ereignisse_heute = self.get_ereignisse_heute()
        
        offen = len([e for e in ereignisse_heute if e['status'] == 'offen'])
        erledigt = len([e for e in ereignisse_heute if e['status'] == 'erledigt'])
        hoch_prioritaet = len([e for e in ereignisse_heute if e['prioritaet'] == 'hoch'])
        
        return {
            'gesamt_heute': len(ereignisse_heute),
            'offen': offen,
            'erledigt': erledigt,
            'hoch_prioritaet': hoch_prioritaet
        }
    
    def get_dienstplan_folgetag(self) -> dict:
        """
        Gibt Dienstplan-Daten für den Folgetag zurück
        
        Returns:
            Dict mit Dienstplan-Daten vom morgigen Tag
        """
        from datetime import datetime, timedelta
        
        # Hole Dienstplan von morgen
        morgen = datetime.now() + timedelta(days=1)
        morgen_datum = morgen.strftime('%Y-%m-%d')
        
        # Hole Dienstpläne und filtere nach Datum
        dienstplaene = self.db.get_aktuelle_dienstplaene(tage=7)  # Bis zu 7 Tage voraus suchen
        
        folgetag_plan = None
        for plan in dienstplaene:
            if plan['datum'] == morgen_datum:
                folgetag_plan = plan
                break
        
        if not folgetag_plan:
            return {
                'vorhanden': False,
                'betreuer': [],
                'dispo': [],
                'kranke': [],
                'gesamt': 0,
                'datum': morgen_datum
            }
        
        # Hole Einträge
        eintraege = self.db.get_dienstplan_eintraege(folgetag_plan['id'])
        
        # Nach Typ gruppieren
        betreuer = [e for e in eintraege if e['dienst_typ'] == 'betreuer']
        dispo = [e for e in eintraege if e['dienst_typ'] == 'dispo']
        kranke = [e for e in eintraege if e['dienst_typ'] == 'krank']
        
        return {
            'vorhanden': True,
            'dienstplan_id': folgetag_plan['id'],
            'dateiname': folgetag_plan['dateiname'],
            'datum': folgetag_plan['datum'],
            'betreuer': betreuer,
            'dispo': dispo,
            'kranke': kranke,
            'gesamt': len(eintraege)
        }
    
    def get_dienstplan_heute(self) -> dict:
        """
        Gibt Dienstplan-Daten für heute zurück
        Prüft automatisch, ob die Datei aktualisiert wurde und lädt sie neu
        Bei blockierter Datei werden die alten Daten angezeigt mit Warnung
        Wenn ein aktiver Dienstplan gesetzt ist, wird dieser angezeigt
        """
        # Prüfe ob ein aktiver Dienstplan gesetzt ist
        aktiver_dienstplan_id = self._get_aktiver_dienstplan_id()
        
        if aktiver_dienstplan_id:
            # Versuche den aktiven Dienstplan zu laden
            dienstplan_data = self.db.get_dienstplan(aktiver_dienstplan_id)
            if dienstplan_data:
                dienstplaene = [dienstplan_data]
            else:
                # Aktiver Dienstplan existiert nicht mehr, lösche Markierung
                self._clear_aktiver_dienstplan()
                dienstplaene = self.db.get_aktuelle_dienstplaene(tage=30)
        else:
            # Hole aktuellsten Dienstplan (erweitere Suche auf 30 Tage zurück)
            dienstplaene = self.db.get_aktuelle_dienstplaene(tage=30)
        
        if not dienstplaene:
            return {
                'vorhanden': False,
                'betreuer': [],
                'dispo': [],
                'kranke': [],
                'gesamt': 0
            }
        
        # Neuester Dienstplan
        dienstplan = dienstplaene[0]
        dienstplan_id = dienstplan['id']
        
        # Prüfe ob Datei sich geändert hat
        datei_geaendert = False
        datei_blockiert = False
        
        try:
            datei_geaendert = self.db.check_dienstplan_datei_geaendert(dienstplan_id)
        except Exception as e:
            print(f"⚠️ Fehler beim Prüfen der Dienstplan-Datei: {e}")
            datei_blockiert = True
        
        if datei_geaendert and not datei_blockiert:
            print(f"🔄 Dienstplan-Datei wurde geändert - Lade neu: {dienstplan['dateiname']}")
            
            # Importiere Datei neu
            erfolg, fehler_msg = self._reimport_dienstplan(dienstplan)
            
            if erfolg:
                print("✅ Dienstplan erfolgreich neu geladen")
                # Hole aktualisierte Daten
                dienstplaene = self.db.get_aktuelle_dienstplaene(tage=1)
                if dienstplaene:
                    dienstplan = dienstplaene[0]
                    dienstplan_id = dienstplan['id']
            else:
                print(f"⚠️ Fehler beim Neu-Laden des Dienstplans: {fehler_msg}")
                # Prüfe ob Datei blockiert ist
                if "PermissionError" in fehler_msg or "blockiert" in fehler_msg.lower():
                    datei_blockiert = True
        
        eintraege = self.db.get_dienstplan_eintraege(dienstplan_id)
        
        # Nach Typ gruppieren
        betreuer = [e for e in eintraege if e['dienst_typ'] == 'betreuer']
        dispo = [e for e in eintraege if e['dienst_typ'] == 'dispo']
        kranke = [e for e in eintraege if e['dienst_typ'] == 'krank']
        
        return {
            'vorhanden': True,
            'dienstplan_id': dienstplan_id,
            'dateiname': dienstplan['dateiname'],
            'datum': dienstplan['datum'],
            'betreuer': betreuer,
            'dispo': dispo,
            'kranke': kranke,
            'gesamt': len(eintraege),
            'neu_geladen': datei_geaendert,
            'datei_blockiert': datei_blockiert
        }
    
    def _reimport_dienstplan(self, dienstplan: dict) -> tuple[bool, str]:
        """
        Importiert einen Dienstplan neu aus der Originaldatei
        
        Args:
            dienstplan: Dict mit Dienstplan-Daten (muss 'pfad' und 'datum' enthalten)
            
        Returns:
            Tuple (Erfolg, Fehlermeldung) - (True, "") bei Erfolg, (False, "Fehler...") bei Fehler
        """
        import sys
        from pathlib import Path
        
        pfad = dienstplan.get('pfad')
        if not pfad or not Path(pfad).exists():
            return False, "Datei nicht gefunden"
        
        try:
            # Importiere DienstplanParser
            sys.path.insert(0, str(Path(__file__).parent))
            from dienstplan_parser import DienstplanParser
            
            # Parse Datei (mit Pfad im Konstruktor)
            parser = DienstplanParser(pfad, db=self.db)
            daten = parser.parse()
            
            if not daten:
                return False, "Parser gab keine Daten zurück"
            
            # Lösche alte Einträge für diesen Dienstplan
            self.db.delete_dienstplan_eintraege(dienstplan['id'])
            
            # Füge neue Einträge hinzu
            for person in daten['betreuer']:
                self.db.add_dienstplan_eintrag(dienstplan['id'], person)
            
            for person in daten['dispo']:
                self.db.add_dienstplan_eintrag(dienstplan['id'], person)
            
            for person in daten['kranke']:
                self.db.add_dienstplan_eintrag(dienstplan['id'], person)
            
            # Aktualisiere mtime
            self.db.update_dienstplan_mtime(dienstplan['id'])
            
            return True, ""
            
        except PermissionError as e:
            fehler = f"PermissionError: Datei ist blockiert (möglicherweise in Excel geöffnet)"
            print(f"❌ {fehler}: {e}")
            return False, fehler
        except Exception as e:
            fehler = f"{type(e).__name__}: {str(e)}"
            print(f"❌ Fehler beim Reimport: {fehler}")
            import traceback
            traceback.print_exc()
            return False, fehler
    
    def format_dashboard_text(self) -> str:
        """Formatiert alle Dashboard-Daten als Text (Tile-basiertes Design folgt)"""
        data = self.get_dashboard_data()
        
        output = "═" * 80 + "\n"
        output += f"  TAGESÜBERSICHT - {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
        output += "═" * 80 + "\n\n"
        
        # Fahrzeuge
        output += "🚗 FAHRZEUGE\n"
        output += "─" * 80 + "\n"
        fz = data['fahrzeuge']
        output += f"  Gesamt: {fz['gesamt']} | Fahrbereit: {fz['fahrbereit']} | "
        output += f"Werkstatt: {fz['werkstatt']} | Wartung: {fz['wartung']} | Defekt: {fz['defekt']}\n"
        output += f"  Bulmor: {fz['bulmor']} | Einsatzfahrzeuge: {fz['einsatz']}\n\n"
        
        # Bulmor-Fahrzeuge
        if fz['bulmor_liste']:
            output += "  🚑 BULMOR-FAHRZEUGE:\n"
            for fahrzeug in fz['bulmor_liste']:
                status_icon = {
                    'fahrbereit': '✓',
                    'werkstatt': '🔧',
                    'wartung': '⚙️',
                    'defekt': '❌'
                }.get(fahrzeug['status'], '?')
                
                output += f"    {status_icon} {fahrzeug['kennzeichen']} ({fahrzeug['typ']}) - "
                output += f"{fahrzeug['status'].upper()}\n"
            output += "\n"
        
        # Einsatzfahrzeuge
        if fz['einsatz_liste']:
            output += "  🚗 EINSATZFAHRZEUGE:\n"
            for fahrzeug in fz['einsatz_liste']:
                status_icon = {
                    'fahrbereit': '✓',
                    'werkstatt': '🔧',
                    'wartung': '⚙️',
                    'defekt': '❌'
                }.get(fahrzeug['status'], '?')
                
                output += f"    {status_icon} {fahrzeug['kennzeichen']} ({fahrzeug['typ']}) - "
                output += f"{fahrzeug['status'].upper()}\n"
            output += "\n"
        
        # Mitarbeiter
        output += "👥 MITARBEITER IM DIENST\n"
        output += "─" * 80 + "\n"
        ma = data['mitarbeiter']
        output += f"  Im Dienst: {ma['im_dienst']} von {ma['gesamt']}\n\n"
        
        if ma['liste_dienst']:
            for mitarbeiter in ma['liste_dienst']:
                dienst_seit = mitarbeiter.get('dienst_start', '')
                if dienst_seit:
                    dienst_seit = datetime.fromisoformat(dienst_seit).strftime('%H:%M')
                output += f"  • {mitarbeiter['vorname']} {mitarbeiter['name']} "
                output += f"({mitarbeiter['position']}) - Seit {dienst_seit} Uhr\n"
        else:
            output += "  Keine Mitarbeiter im Dienst\n"
        output += "\n"
        
        # Statistik
        output += "📊 STATISTIK\n"
        output += "─" * 80 + "\n"
        stat = data['statistik']
        output += f"  Ereignisse heute: {stat['gesamt_heute']} | "
        output += f"Offen: {stat['offen']} | Erledigt: {stat['erledigt']} | "
        output += f"Hohe Priorität: {stat['hoch_prioritaet']}\n\n"
        
        # Offene Ereignisse
        output += "📋 OFFENE EREIGNISSE\n"
        output += "─" * 80 + "\n"
        
        ereignisse = data['ereignisse_offen']
        if ereignisse:
            for e in ereignisse[:10]:  # Maximal 10 anzeigen
                prio_icon = {'hoch': '🔴', 'normal': '🟡', 'niedrig': '🟢'}.get(e['prioritaet'], '⚪')
                erstellt = datetime.fromisoformat(e['erstellt_am']).strftime('%d.%m. %H:%M')
                
                output += f"  {prio_icon} [{e['id']}] {e['titel']}\n"
                output += f"     {e['kategorie']} | Erstellt: {erstellt}\n"
                if e.get('beschreibung'):
                    output += f"     {e['beschreibung'][:70]}...\n" if len(e.get('beschreibung', '')) > 70 else f"     {e['beschreibung']}\n"
                output += "\n"
        else:
            output += "  Keine offenen Ereignisse\n\n"
        
        output += "═" * 80 + "\n"
        
        return output
    
    # Ereignis-Aktionen
    
    def neues_ereignis(self, titel: str, kategorie: str, **kwargs) -> int:
        """Erstellt ein neues Ereignis"""
        return self.db.add_ereignis(titel, kategorie, **kwargs)
    
    def ereignis_erledigen(self, ereignis_id: int):
        """Markiert Ereignis als erledigt"""
        self.db.ereignis_als_erledigt_markieren(ereignis_id)
    
    def ereignis_wiederoeffnen(self, ereignis_id: int):
        """Öffnet erledigtes Ereignis wieder"""
        self.db.ereignis_wiederoeffnen(ereignis_id)
    
    def ereignis_loeschen(self, ereignis_id: int):
        """Löscht ein Ereignis"""
        self.db.ereignis_loeschen(ereignis_id)
    
    # Fahrzeug-Aktionen
    
    def fahrzeug_hinzufuegen(self, kennzeichen: str, typ: str, **kwargs) -> int:
        """Fügt neues Fahrzeug hinzu"""
        return self.db.add_fahrzeug(kennzeichen, typ, **kwargs)
    
    def fahrzeug_status_aendern(self, fahrzeug_id: int, status: str):
        """Ändert Fahrzeugstatus"""
        self.db.update_fahrzeug_status(fahrzeug_id, status)
    
    # Mitarbeiter-Aktionen
    
    def mitarbeiter_hinzufuegen(self, name: str, vorname: str, position: str, **kwargs) -> int:
        """Fügt neuen Mitarbeiter hinzu"""
        return self.db.add_mitarbeiter(name, vorname, position, **kwargs)
    
    def dienst_starten(self, mitarbeiter_id: int):
        """Startet Dienst für Mitarbeiter"""
        self.db.dienst_starten(mitarbeiter_id)
    
    def dienst_beenden(self, mitarbeiter_id: int):
        """Beendet Dienst für Mitarbeiter"""
        self.db.dienst_beenden(mitarbeiter_id)


def execute_dashboard() -> str:
    """Hauptfunktion für Dashboard - wird von GUI aufgerufen"""
    try:
        dashboard = DashboardManager()
        return dashboard.format_dashboard_text()
    except Exception as e:
        return f"Fehler beim Laden des Dashboards:\n{str(e)}"


if __name__ == "__main__":
    # Test
    print(execute_dashboard())
