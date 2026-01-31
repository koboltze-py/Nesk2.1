"""
Überprüft Namen-Diskrepanzen zwischen gespeicherten Daten und aktuellem Dienstplan
"""
import sys
import os

# Füge Projektverzeichnis zum Path hinzu
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Database.database import Database

# Initialisiere Datenbank
db = Database()

# Lade gespeicherte Teamplanung
all_data = db.load_all_teamplanung()

# Sammle alle gespeicherten Namen
saved_names = set()
for zeitfenster in ['tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtdienst_frueh', 'nachtdienst_spaet']:
    planning = all_data.get(zeitfenster, {})
    for team_id, members in planning.items():
        for m in members:
            saved_names.add(m['anzeigename'])

print(f"✅ {len(saved_names)} gespeicherte Mitarbeiter-Namen gefunden:")
for name in sorted(saved_names):
    print(f"  - {name}")

# Lade aktuellen Dienstplan aus Datenbank
dienstplan_data = db.get_dienstplan_data()

# Sammle Namen aus aktuellem Dienstplan
dienstplan_names = set()
if dienstplan_data:
    for ma in dienstplan_data.get('betreuer', []):
        dienstplan_names.add(ma['anzeigename'])
    for ma in dienstplan_data.get('dispo', []):
        dienstplan_names.add(ma['anzeigename'])

print(f"\n✅ {len(dienstplan_names)} Mitarbeiter im aktuellen Dienstplan:")
for name in sorted(dienstplan_names):
    print(f"  - {name}")

# Finde Diskrepanzen
only_in_saved = saved_names - dienstplan_names
only_in_dienstplan = dienstplan_names - saved_names

if only_in_saved:
    print(f"\n⚠️ {len(only_in_saved)} Namen NUR in gespeicherten Daten:")
    for name in sorted(only_in_saved):
        print(f"  - {name}")

if only_in_dienstplan:
    print(f"\n⚠️ {len(only_in_dienstplan)} Namen NUR im Dienstplan:")
    for name in sorted(only_in_dienstplan):
        print(f"  - {name}")

if not only_in_saved and not only_in_dienstplan:
    print("\n✅ Alle Namen stimmen überein!")
