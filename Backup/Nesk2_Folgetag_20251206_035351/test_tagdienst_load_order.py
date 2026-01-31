"""Test der Lade-Reihenfolge für Tagdienst-Planung"""
import json
import os

json_path = "Json/teamplanung.json"

print("=== SCHRITT 1: JSON laden ===")
with open(json_path, 'r', encoding='utf-8') as f:
    planung_data = json.load(f)

print(f"\ntagdienst_vormittag vorhanden: {'tagdienst_vormittag' in planung_data}")
print(f"tagdienst_nachmittag vorhanden: {'tagdienst_nachmittag' in planung_data}")

# Simuliere die Lade-Logik
tagdienst_vormittag_planning = None
tagdienst_nachmittag_planning = None

print("\n=== SCHRITT 2: Lade-Logik wie in _load_teamplanung_from_json ===")

# Tagdienst Vormittag - nur überschreiben wenn Daten vorhanden
if "tagdienst_vormittag" in planung_data:
    tagdienst_vormittag_planning = {
        'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
    }
    for team_id, mitarbeiter_list in planung_data["tagdienst_vormittag"].items():
        tagdienst_vormittag_planning[team_id] = mitarbeiter_list
    print(f"Vormittag geladen: {sum(len(v) for v in tagdienst_vormittag_planning.values())} Mitarbeiter")

# Tagdienst Nachmittag - nur überschreiben wenn Daten vorhanden
if "tagdienst_nachmittag" in planung_data:
    tagdienst_nachmittag_planning = {
        'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []
    }
    for team_id, mitarbeiter_list in planung_data["tagdienst_nachmittag"].items():
        tagdienst_nachmittag_planning[team_id] = mitarbeiter_list
    print(f"Nachmittag geladen: {sum(len(v) for v in tagdienst_nachmittag_planning.values())} Mitarbeiter")

print("\n=== SCHRITT 3: Prüfe ob Dicts existieren ===")
print(f"tagdienst_vormittag_planning ist None: {tagdienst_vormittag_planning is None}")
print(f"tagdienst_nachmittag_planning ist None: {tagdienst_nachmittag_planning is None}")

print("\n=== SCHRITT 4: Simuliere hasattr-Prüfung in _show_tagdienst_planning ===")

class DummySelf:
    pass

self = DummySelf()
self.tagdienst_vormittag_planning = tagdienst_vormittag_planning
self.tagdienst_nachmittag_planning = tagdienst_nachmittag_planning

print(f"hasattr(self, 'tagdienst_vormittag_planning'): {hasattr(self, 'tagdienst_vormittag_planning')}")
print(f"hasattr(self, 'tagdienst_nachmittag_planning'): {hasattr(self, 'tagdienst_nachmittag_planning')}")

# Simuliere die Initialisierung in _show_tagdienst_planning
if not hasattr(self, 'tagdienst_vormittag_planning'):
    print("WÜRDE Vormittag neu initialisieren (aber sollte nicht passieren)")
    self.tagdienst_vormittag_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
else:
    print("Vormittag existiert bereits, KEINE Neu-Initialisierung")

if not hasattr(self, 'tagdienst_nachmittag_planning'):
    print("WÜRDE Nachmittag neu initialisieren (aber sollte nicht passieren)")
    self.tagdienst_nachmittag_planning = {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
else:
    print("Nachmittag existiert bereits, KEINE Neu-Initialisierung")

print("\n=== SCHRITT 5: Finale Anzahl Mitarbeiter ===")
if self.tagdienst_vormittag_planning:
    print(f"Vormittag FINAL: {sum(len(v) for v in self.tagdienst_vormittag_planning.values())} Mitarbeiter")
    for team, mitarbeiter in self.tagdienst_vormittag_planning.items():
        if mitarbeiter:
            print(f"  {team}: {[m['anzeigename'] for m in mitarbeiter]}")

if self.tagdienst_nachmittag_planning:
    print(f"\nNachmittag FINAL: {sum(len(v) for v in self.tagdienst_nachmittag_planning.values())} Mitarbeiter")
    for team, mitarbeiter in self.tagdienst_nachmittag_planning.items():
        if mitarbeiter:
            print(f"  {team}: {[m['anzeigename'] for m in mitarbeiter]}")
