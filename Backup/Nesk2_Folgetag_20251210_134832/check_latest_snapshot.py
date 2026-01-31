#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prüft den Inhalt des neuesten Snapshots"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from Database.db_handler import DatabaseHandler

db = DatabaseHandler()

print("🔍 Lade neuesten AutoSave-Snapshot...")
print("=" * 80)

all_snapshots = db.get_all_teamplanung_snapshots()
autosave_snapshots = [s for s in all_snapshots if s['name'].startswith('AutoSave_')]
latest = sorted(autosave_snapshots, key=lambda x: x['erstellt_am'], reverse=True)[0]

print(f"✅ Snapshot: {latest['name']}")
print(f"   ID: {latest['id']}")
print(f"   Erstellt: {latest['erstellt_am']}")
print("\n" + "=" * 80)

snapshot_data = db.load_teamplanung_snapshot(latest['id'])

print(f"📦 snapshot_data keys: {list(snapshot_data.keys())}")
if 'teamplanung_daten' in snapshot_data:
    tp_daten = snapshot_data['teamplanung_daten']
    print(f"📦 teamplanung_daten type: {type(tp_daten)}")
    print(f"📦 teamplanung_daten keys: {list(tp_daten.keys()) if isinstance(tp_daten, dict) else 'NOT A DICT!'}")
else:
    print("❌ Kein 'teamplanung_daten' key im snapshot!")

for zeitfenster_key in ['tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtschicht_frueh', 'nachtschicht_spaet']:
    if zeitfenster_key in snapshot_data:
        print(f"\n📋 {zeitfenster_key.upper()}:")
        print("-" * 80)
        
        data = snapshot_data[zeitfenster_key]
        
        # Zähle Mitarbeiter pro Team
        for team_key in ['verfuegbar', 'vorfeld', 'terminal', 'c72', 'bulmor', 'springer']:
            if team_key in data:
                count = len(data[team_key])
                if count > 0:
                    icon = "📦" if team_key == "verfuegbar" else "👥"
                    print(f"   {icon} {team_key:12s}: {count:2d} Mitarbeiter")
                    if team_key != "verfuegbar" and count > 0:
                        # Zeige erste 5 Namen
                        for i, name in enumerate(data[team_key][:5]):
                            print(f"      - {name}")
                        if count > 5:
                            print(f"      ... und {count-5} weitere")

print("\n" + "=" * 80)
print("📊 ZUSAMMENFASSUNG FÜR EXCEL-EXPORT:")
print("-" * 80)

if 'teamplanung_daten' not in snapshot_data:
    print("❌ Keine teamplanung_daten im Snapshot!")
else:
    for zeitfenster_key in ['tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtschicht_frueh', 'nachtschicht_spaet']:
        if zeitfenster_key in snapshot_data['teamplanung_daten']:
            # Filtere verfuegbar raus (wie im Excel-Export)
            filtered = {k: v for k, v in snapshot_data['teamplanung_daten'][zeitfenster_key].items() if k != 'verfuegbar'}
            total_assigned = sum(len(team) for team in filtered.values())
            
            print(f"\n{zeitfenster_key}:")
            print(f"  Total Teams: {len(snapshot_data['teamplanung_daten'][zeitfenster_key])}")
            for team_key, members in snapshot_data['teamplanung_daten'][zeitfenster_key].items():
                print(f"    {team_key}: {len(members)} Mitarbeiter")
            
            if total_assigned > 0:
                print(f"  ✅ {total_assigned} Mitarbeiter in Teams eingeteilt (ohne verfuegbar)")
            else:
                print(f"  ❌ KEINE Mitarbeiter in Teams (alle noch in 'verfuegbar')")
