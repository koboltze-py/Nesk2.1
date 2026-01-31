#!/usr/bin/env python3
"""
Test-Script: Überprüft ob die Excel-Farb-Anreicherung korrekt funktioniert
"""
import sys
import os

# Pfad zum Projekt hinzufügen
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from Function.dashboard import DashboardManager
from Function.settings_manager import SettingsManager

def test_excel_farb_anreicherung():
    """Testet die Excel-Farb-Anreicherung"""
    print("=== Test: Excel-Farb-Anreicherung ===")
    
    try:
        # Settings und Dashboard Manager initialisieren
        settings_mgr = SettingsManager()
        dashboard_mgr = DashboardManager()
        
        # Dienstplan-Daten aus Database laden (ohne Excel-Farben)
        dienstplan_data = dashboard_mgr.get_dienstplan_heute()
        
        if not dienstplan_data['vorhanden']:
            print("❌ Kein Dienstplan in der Datenbank gefunden")
            return
        
        print(f"✅ Dienstplan geladen: {dienstplan_data['dateiname']}")
        print(f"   Betreuer: {len(dienstplan_data['betreuer'])}")
        print(f"   Dispo: {len(dienstplan_data['dispo'])}")
        
        # Simulation der Excel-Anreicherung (vereinfachte Version)
        from Function.dienstplan_parser import DienstplanParser
        
        # Aktuellen Excel-Pfad ermitteln
        settings = settings_mgr.get_all()
        excel_pfad = None
        
        # Versuche den aktuellen Dienstplan aus Database zu finden
        dienstplaene = dashboard_mgr.db.get_aktuelle_dienstplaene(tage=1)
        if dienstplaene:
            excel_pfad = dienstplaene[0].get('pfad')
        
        if not excel_pfad or not os.path.exists(excel_pfad):
            print(f"❌ Kein gültiger Excel-Pfad gefunden: {excel_pfad}")
            return
        
        print(f"📊 Excel-Datei: {excel_pfad}")
        
        # Parser erstellen und Excel direkt parsen
        parser = DienstplanParser(excel_pfad)
        result = parser.parse()
        
        if not result['success']:
            print(f"❌ Fehler beim Parsen der Excel-Datei: {result['error']}")
            return
        
        # Mapping erstellen
        excel_mapping = {}
        
        for kategorie in ['betreuer', 'dispo']:
            for excel_person in result.get(kategorie, []):
                anzeigename = excel_person.get('anzeigename')
                if anzeigename:
                    excel_mapping[anzeigename] = excel_person
        
        print(f"✅ Excel-Mapping erstellt für {len(excel_mapping)} Personen")
        
        # Bulmorfahrer zählen und anzeigen
        bulmorfahrer_excel = []
        bulmorfahrer_db_nach_anreicherung = []
        
        for name, data in excel_mapping.items():
            if data.get('ist_bulmorfahrer'):
                bulmorfahrer_excel.append(name)
        
        print(f"🚗 Bulmorfahrer in Excel gefunden: {len(bulmorfahrer_excel)}")
        for name in bulmorfahrer_excel:
            excel_data = excel_mapping[name]
            farbe = excel_data.get('dienst_farbe_hex', 'keine')
            print(f"   - {name} (Farbe: {farbe})")
        
        # Database-Daten anreichern (Simulation)
        angereichert = 0
        
        for kategorie in ['betreuer', 'dispo']:
            if kategorie in dienstplan_data:
                for db_person in dienstplan_data[kategorie]:
                    anzeigename = db_person.get('anzeigename')
                    if anzeigename in excel_mapping:
                        excel_person = excel_mapping[anzeigename]
                        
                        # Farb-Felder übertragen
                        db_person['dienst_farbe'] = excel_person.get('dienst_farbe')
                        db_person['dienst_farbe_hex'] = excel_person.get('dienst_farbe_hex')
                        db_person['zeilen_farbe'] = excel_person.get('zeilen_farbe')
                        db_person['ist_bulmorfahrer'] = excel_person.get('ist_bulmorfahrer', False)
                        angereichert += 1
                        
                        if excel_person.get('ist_bulmorfahrer'):
                            bulmorfahrer_db_nach_anreicherung.append(anzeigename)
        
        print(f"✅ {angereichert} Datensätze mit Excel-Farben angereichert")
        print(f"🚗 Bulmorfahrer in DB nach Anreicherung: {len(bulmorfahrer_db_nach_anreicherung)}")
        
        # Vergleich
        if len(bulmorfahrer_excel) == len(bulmorfahrer_db_nach_anreicherung):
            print("✅ SUCCESS: Alle Bulmorfahrer wurden korrekt übertragen!")
        else:
            print(f"❌ FEHLER: Excel={len(bulmorfahrer_excel)}, DB={len(bulmorfahrer_db_nach_anreicherung)}")
            print("   Fehlende in DB:", set(bulmorfahrer_excel) - set(bulmorfahrer_db_nach_anreicherung))
        
        # Test der GUI-Listenansicht Logik
        print("\n=== Test: GUI-Farb-Logik ===")
        for person in dienstplan_data['betreuer'][:5]:  # Erste 5 testen
            name = person.get('anzeigename')
            ist_bulmorfahrer = person.get('ist_bulmorfahrer', False)
            dienst_farbe = person.get('dienst_farbe')
            dienst_farbe_hex = person.get('dienst_farbe_hex')
            
            # GUI-Logik simulieren
            if ist_bulmorfahrer or dienst_farbe == 'yellow' or (dienst_farbe_hex and 'FFFF00' in str(dienst_farbe_hex).upper()):
                hintergrund = "GELB (Bulmorfahrer)"
            else:
                hintergrund = "NORMAL"
                
            print(f"   {name}: {hintergrund} | ist_bulmorfahrer={ist_bulmorfahrer} | farbe_hex={dienst_farbe_hex}")
        
    except Exception as e:
        print(f"❌ Fehler beim Test: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_excel_farb_anreicherung()