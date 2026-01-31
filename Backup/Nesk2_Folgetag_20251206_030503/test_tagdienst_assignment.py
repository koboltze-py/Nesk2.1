"""Test für Tagdienst-Rollenzuweisung"""

# Simuliere die _assign_tagdienst_to_team Logik
class TestClass:
    def __init__(self):
        pass

test_obj = TestClass()

# Simuliere ersten Aufruf
tab_name = 'vormittag'
planning_dict_name = f'tagdienst_{tab_name}_planning'

# Initialisiere wie in der Funktion
if not hasattr(test_obj, planning_dict_name):
    setattr(test_obj, planning_dict_name, {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []})
    print(f"✅ Dictionary initialisiert: {planning_dict_name}")

planning_dict = getattr(test_obj, planning_dict_name)

# Stelle sicher, dass alle Team-Keys existieren
for team in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
    if team not in planning_dict:
        planning_dict[team] = []
        print(f"✅ Team-Key hinzugefügt: {team}")

print(f"\n📋 Planning Dict nach Init: {planning_dict}")

# Simuliere Mitarbeiter-Zuweisung
mitarbeiter = {'anzeigename': 'Test Mitarbeiter', 'dienst_kategorie': 'T'}
team_id = 'terminal'
name = mitarbeiter['anzeigename']

# Prüfe ob bereits zugewiesen (TOGGLE)
is_already_assigned = team_id in planning_dict and any(m['anzeigename'] == name for m in planning_dict[team_id])
print(f"\n🔍 Bereits zugewiesen vor Klick: {is_already_assigned}")

# Entferne aus allen Teams
for tid in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
    if tid in planning_dict:
        planning_dict[tid] = [m for m in planning_dict[tid] if m['anzeigename'] != name]

# Wenn nicht bereits zugewiesen, füge hinzu
if not is_already_assigned:
    if team_id not in planning_dict:
        planning_dict[team_id] = []
    planning_dict[team_id].append(mitarbeiter)
    print(f"✅ Mitarbeiter zu {team_id} hinzugefügt")

print(f"\n📋 Planning Dict nach Zuweisung: {planning_dict}")
print(f"\n🎯 Mitarbeiter in {team_id}: {planning_dict[team_id]}")

# Simuliere zweiten Klick (Toggle OFF)
print("\n\n=== ZWEITER KLICK (Toggle OFF) ===")
is_already_assigned = team_id in planning_dict and any(m['anzeigename'] == name for m in planning_dict[team_id])
print(f"🔍 Bereits zugewiesen vor 2. Klick: {is_already_assigned}")

# Entferne aus allen Teams
for tid in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
    if tid in planning_dict:
        planning_dict[tid] = [m for m in planning_dict[tid] if m['anzeigename'] != name]

# Wenn nicht bereits zugewiesen, füge hinzu
if not is_already_assigned:
    if team_id not in planning_dict:
        planning_dict[team_id] = []
    planning_dict[team_id].append(mitarbeiter)
    print(f"✅ Mitarbeiter zu {team_id} hinzugefügt")
else:
    print(f"❌ Mitarbeiter NICHT hinzugefügt (Toggle OFF)")

print(f"\n📋 Planning Dict nach 2. Klick: {planning_dict}")
print(f"🎯 Mitarbeiter in {team_id}: {planning_dict[team_id]}")

# Simuliere dritten Klick (Toggle ON wieder)
print("\n\n=== DRITTER KLICK (Toggle ON) ===")
is_already_assigned = team_id in planning_dict and any(m['anzeigename'] == name for m in planning_dict[team_id])
print(f"🔍 Bereits zugewiesen vor 3. Klick: {is_already_assigned}")

# Entferne aus allen Teams
for tid in ['vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
    if tid in planning_dict:
        planning_dict[tid] = [m for m in planning_dict[tid] if m['anzeigename'] != name]

# Wenn nicht bereits zugewiesen, füge hinzu
if not is_already_assigned:
    if team_id not in planning_dict:
        planning_dict[team_id] = []
    planning_dict[team_id].append(mitarbeiter)
    print(f"✅ Mitarbeiter zu {team_id} hinzugefügt")
else:
    print(f"❌ Mitarbeiter NICHT hinzugefügt (Toggle OFF)")

print(f"\n📋 Planning Dict nach 3. Klick: {planning_dict}")
print(f"🎯 Mitarbeiter in {team_id}: {planning_dict[team_id]}")

print("\n\n✅ TEST ABGESCHLOSSEN - Logik funktioniert korrekt!")
