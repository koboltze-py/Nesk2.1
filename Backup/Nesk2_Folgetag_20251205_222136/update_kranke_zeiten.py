"""
Script zum Aktualisieren der kranken Mitarbeiter mit Zeiten aus der Excel-Datei
"""
import sys
sys.path.insert(0, 'Database')
sys.path.insert(0, 'Function')

from db_handler import DatabaseHandler
from dienstplan_parser import DienstplanParser

print("=" * 80)
print("AKTUALISIERUNG: Kranke Mitarbeiter mit Zeiten")
print("=" * 80)
print()

# Datenbank öffnen
db = DatabaseHandler()

# Hole aktuellen Dienstplan
dienstplaene = db.get_aktuelle_dienstplaene(tage=1)

if not dienstplaene:
    print("❌ Kein Dienstplan für heute gefunden")
    sys.exit(1)

dienstplan = dienstplaene[0]
pfad = dienstplan.get('pfad')

print(f"📄 Dienstplan: {dienstplan.get('dateiname')}")
print(f"📁 Pfad: {pfad}")
print()

# Parse Excel neu
parser = DienstplanParser(pfad)
daten = parser.parse()

print(f"✅ Excel geparst - {len(daten.get('kranke', []))} kranke Mitarbeiter gefunden")
print()

# Lösche alte Einträge
print("🗑️ Lösche alte Dienstplan-Einträge...")
db.delete_dienstplan_eintraege(dienstplan['id'])

# Füge neue Einträge hinzu
print("➕ Füge aktualisierte Einträge hinzu...")

for person in daten['betreuer']:
    db.add_dienstplan_eintrag(dienstplan['id'], person)

for person in daten['dispo']:
    db.add_dienstplan_eintrag(dienstplan['id'], person)

for person in daten['kranke']:
    db.add_dienstplan_eintrag(dienstplan['id'], person)
    if person.get('start_zeit') and person.get('end_zeit'):
        print(f"  ✓ {person['anzeigename']}: {person['start_zeit'].strftime('%H:%M')} - {person['end_zeit'].strftime('%H:%M')}")

# Aktualisiere mtime
db.update_dienstplan_mtime(dienstplan['id'])

print()
print("=" * 80)
print("✅ FERTIG - Dienstplan wurde aktualisiert")
print("=" * 80)
