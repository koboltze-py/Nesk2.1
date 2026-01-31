#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prüft die Sortierung der Snapshots"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from Database.db_handler import DatabaseHandler

db = DatabaseHandler()

print("📊 Alle AutoSave-Snapshots:")
print("-" * 80)

all_snapshots = db.get_all_teamplanung_snapshots()
autosave_snapshots = [s for s in all_snapshots if s['name'].startswith('AutoSave_')]

# Zeige alle
for s in autosave_snapshots:
    print(f"ID: {s['id']:3d} | Name: {s['name']:30s} | Erstellt: {s['erstellt_am']}")

print("\n" + "=" * 80)
print("🔝 Nach 'erstellt_am' sortiert (reverse=True):")
print("-" * 80)

sorted_snapshots = sorted(autosave_snapshots, key=lambda x: x['erstellt_am'], reverse=True)
for i, s in enumerate(sorted_snapshots[:5]):  # Nur die ersten 5
    marker = "👉 DIESER WIRD GELADEN" if i == 0 else ""
    print(f"#{i+1} | ID: {s['id']:3d} | Name: {s['name']:30s} | Erstellt: {s['erstellt_am']} {marker}")

print("\n" + "=" * 80)
print("🆕 Nach 'id' sortiert (reverse=True) - zum Vergleich:")
print("-" * 80)

sorted_by_id = sorted(autosave_snapshots, key=lambda x: x['id'], reverse=True)
for i, s in enumerate(sorted_by_id[:5]):
    marker = "👉 NEUESTER EINTRAG" if i == 0 else ""
    print(f"#{i+1} | ID: {s['id']:3d} | Name: {s['name']:30s} | Erstellt: {s['erstellt_am']} {marker}")
