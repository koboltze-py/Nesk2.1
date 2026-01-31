"""Script um Teamplanung-Datenbank zu prüfen"""
import sys
from pathlib import Path

# Pfad zu Nesk2 hinzufügen
sys.path.insert(0, str(Path(__file__).parent))

from Database.db_handler import DatabaseHandler

db = DatabaseHandler()

print("=== TEAMPLANUNG DATENBANK STATUS ===\n")

result = db.load_all_teamplanung()

for zeitfenster in ['tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtdienst_frueh', 'nachtdienst_spaet']:
    data = result.get(zeitfenster, {})
    total = sum(len(v) for v in data.values() if isinstance(v, list))
    print(f'{zeitfenster}: {total} Mitarbeiter')
    print(f'  Teams: {list(data.keys())}')
    
    for team, members in data.items():
        if isinstance(members, list) and len(members) > 0:
            names = [m.get('anzeigename', 'Unknown') if isinstance(m, dict) else str(m) for m in members[:5]]
            print(f'    {team}: {len(members)} Mitarbeiter -> {names}')
    print()
