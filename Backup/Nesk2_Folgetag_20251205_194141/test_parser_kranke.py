import sys
sys.path.insert(0, 'Function')
sys.path.insert(0, 'Database')

from dienstplan_parser import DienstplanParser
from db_handler import DatabaseHandler

# Hole den aktuellen Dienstplan aus der DB
db = DatabaseHandler()
dienstplaene = db.get_aktuelle_dienstplaene(tage=1)

if not dienstplaene:
    print("❌ Kein Dienstplan für heute gefunden")
    sys.exit(1)

dienstplan = dienstplaene[0]
pfad = dienstplan.get('pfad')

print(f"📄 Verwende Dienstplan: {dienstplan.get('dateiname')}")
print(f"📁 Pfad: {pfad}\n")

# Parse die Datei
parser = DienstplanParser(pfad)
daten = parser.parse()

print("=== KRANKE MITARBEITER AUS EXCEL ===\n")
print(f"Anzahl kranke: {len(daten.get('kranke', []))}\n")

for person in daten.get('kranke', []):
    print(f"Name: {person['anzeigename']}")
    print(f"  start_zeit: {person.get('start_zeit', 'FEHLT')}")
    print(f"  end_zeit: {person.get('end_zeit', 'FEHLT')}")
    print(f"  dienst_kategorie: {person.get('dienst_kategorie', 'FEHLT')}")
    
    beginn = person.get('start_zeit', '')
    ende = person.get('end_zeit', '')
    
    if beginn and ende:
        try:
            beginn_std = int(beginn.split(':')[0])
            ende_std = int(ende.split(':')[0])
            
            if beginn_std < 13:
                print(f"  → TAGDIENST (beginn={beginn_std} < 13)")
            elif ende_std >= 19:
                print(f"  → NACHTDIENST (ende={ende_std} >= 19)")
            else:
                print(f"  → Kein Tag/Nacht (beginn={beginn_std}, ende={ende_std})")
        except Exception as e:
            print(f"  → Fehler: {e}")
    else:
        print(f"  → Keine Zeiten vorhanden")
    print()
