"""Debug-Script um zu prüfen welche Daten vom DashboardManager kommen"""
import sys
from pathlib import Path

# Füge den Projektpfad hinzu
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Importiere Dashboard
from Function.dashboard import DashboardManager

print("=" * 80)
print("TESTE DASHBOARDMANAGER BULMORFAHRER-DATEN")  
print("=" * 80)

try:
    # Erstelle DashboardManager
    dashboard_mgr = DashboardManager()
    
    # Hole Dienstplan-Daten
    dienstplan_data = dashboard_mgr.get_dienstplan_heute()
    
    if not dienstplan_data['vorhanden']:
        print("❌ Kein Dienstplan vorhanden")
        sys.exit(1)
    
    print(f"✓ Dienstplan gefunden")
    
    # Prüfe alle Kategorien
    for kategorie in ['betreuer', 'dispo']:
        mitarbeiter_liste = dienstplan_data.get(kategorie, [])
        print(f"\n{kategorie.upper()} ({len(mitarbeiter_liste)} Personen):")
        
        for person in mitarbeiter_liste:
            name = person.get('anzeigename', 'Unbekannt')
            dienst_kat = person.get('dienst_kategorie', '-')
            ist_bulmorfahrer = person.get('ist_bulmorfahrer', False)
            dienst_farbe = person.get('dienst_farbe')
            dienst_farbe_hex = person.get('dienst_farbe_hex')
            zeilen_farbe = person.get('zeilen_farbe')
            
            # Zeige nur relevante Felder
            infos = []
            if ist_bulmorfahrer:
                infos.append("✓ BULMORFAHRER")
            if dienst_farbe:
                infos.append(f"farbe={dienst_farbe}")
            if dienst_farbe_hex:
                infos.append(f"hex={dienst_farbe_hex}")
            if zeilen_farbe:
                infos.append(f"zeile={zeilen_farbe}")
            
            info_text = " | ".join(infos) if infos else "keine Farb-Daten"
            print(f"  {name:<20} {dienst_kat:<5} → {info_text}")
    
    # Zeige verfügbare Felder eines Beispiel-Mitarbeiters
    beispiel_person = None
    for kategorie in ['betreuer', 'dispo']:
        if dienstplan_data.get(kategorie):
            beispiel_person = dienstplan_data[kategorie][0]
            break
    
    if beispiel_person:
        print(f"\n" + "=" * 50)
        print("VERFÜGBARE FELDER (Beispiel-Person):")
        print("=" * 50)
        for key, value in beispiel_person.items():
            if value is not None and value != "":
                print(f"  {key}: {value}")
    
except Exception as e:
    print(f"❌ Fehler: {e}")
    import traceback
    traceback.print_exc()