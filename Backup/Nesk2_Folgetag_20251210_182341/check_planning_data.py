"""
Debug-Script: Überprüfe welche Planning-Variablen existieren und welche Daten sie enthalten
"""
import sys
sys.path.insert(0, 'Database')
from db_handler import DatabaseHandler

db = DatabaseHandler()

# Lade neuesten AutoSave Snapshot
snapshots = db.get_all_teamplanung_snapshots()
if not snapshots:
    print("Keine Snapshots gefunden")
    sys.exit(0)

autosave = [s for s in snapshots if s['name'].startswith('AutoSave_')]
if not autosave:
    print("Kein AutoSave-Snapshot gefunden")
    sys.exit(0)

latest = autosave[0]
print(f"Neuester AutoSave: {latest['name']}")
print(f"Datum: {latest['dienstplan_datum']}")
print(f"Erstellt: {latest['erstellt_am']}")
print()

# Lade Snapshot-Daten
snapshot = db.load_teamplanung_snapshot(latest['id'])
teamplanung_daten = snapshot.get('teamplanung_daten', {})

print("Zeitfenster in Snapshot:")
for zeitfenster, mitarbeiter_liste in teamplanung_daten.items():
    print(f"\n{zeitfenster}: {len(mitarbeiter_liste)} Mitarbeiter")
    
    # Gruppiere nach team_id
    teams = {}
    for ma in mitarbeiter_liste:
        team_id = ma.get('team_id', 'UNBEKANNT')
        if team_id not in teams:
            teams[team_id] = []
        teams[team_id].append(ma['anzeigename'])
    
    for team_id, namen in teams.items():
        print(f"  {team_id}: {len(namen)} - {', '.join(namen[:3])}{' ...' if len(namen) > 3 else ''}")
