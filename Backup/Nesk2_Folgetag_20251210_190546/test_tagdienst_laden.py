"""Test ob Tagdienst-Planung korrekt geladen wird"""
import json
import os
import sys

# Bestimme Pfad
if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

json_path = os.path.join(base_path, "Json", "teamplanung.json")

print(f"JSON Pfad: {json_path}")
print(f"Existiert: {os.path.exists(json_path)}")

with open(json_path, 'r', encoding='utf-8') as f:
    planung_data = json.load(f)

print("\n=== TAGDIENST VORMITTAG ===")
if "tagdienst_vormittag" in planung_data:
    for team_id, mitarbeiter_list in planung_data["tagdienst_vormittag"].items():
        if mitarbeiter_list:
            print(f"\n{team_id.upper()}: {len(mitarbeiter_list)} Mitarbeiter")
            for ma in mitarbeiter_list:
                print(f"  - {ma['anzeigename']} ({ma.get('dienst_kategorie', '?')})")
else:
    print("NICHT GEFUNDEN!")

print("\n=== TAGDIENST NACHMITTAG ===")
if "tagdienst_nachmittag" in planung_data:
    for team_id, mitarbeiter_list in planung_data["tagdienst_nachmittag"].items():
        if mitarbeiter_list:
            print(f"\n{team_id.upper()}: {len(mitarbeiter_list)} Mitarbeiter")
            for ma in mitarbeiter_list:
                print(f"  - {ma['anzeigename']} ({ma.get('dienst_kategorie', '?')})")
else:
    print("NICHT GEFUNDEN!")

# Simuliere Laden wie in der App
print("\n=== SIMULATION WIE IN DER APP ===")
tagdienst_vormittag_planning = {
    'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
}

if "tagdienst_vormittag" in planung_data:
    for team_id, mitarbeiter_list in planung_data["tagdienst_vormittag"].items():
        tagdienst_vormittag_planning[team_id] = mitarbeiter_list

print("\nGeladen in tagdienst_vormittag_planning:")
for team_id, mitarbeiter_list in tagdienst_vormittag_planning.items():
    if mitarbeiter_list:
        print(f"{team_id}: {len(mitarbeiter_list)} Mitarbeiter")
        for ma in mitarbeiter_list:
            print(f"  - {ma['anzeigename']}")

# Teste Vergleich wie in _create_tagdienst_mitarbeiter_row
print("\n=== TEST VERGLEICH ===")
test_name = "Loukili"
planning_dict_name = 'tagdienst_vormittag_planning'

for team_id in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
    if team_id in tagdienst_vormittag_planning:
        is_assigned = any(m['anzeigename'] == test_name for m in tagdienst_vormittag_planning[team_id])
        if is_assigned:
            print(f"{test_name} ist in Team {team_id} zugewiesen!")
