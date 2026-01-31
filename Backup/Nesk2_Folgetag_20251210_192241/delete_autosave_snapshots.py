"""
Lösche ALLE AutoSave-Snapshots aus der Datenbank
"""
import sys
sys.path.insert(0, 'Database')
from db_handler import DatabaseHandler

db = DatabaseHandler()

# Lade alle Snapshots
snapshots = db.get_all_teamplanung_snapshots()

if not snapshots:
    print("Keine Snapshots gefunden.")
    sys.exit(0)

# Finde AutoSave-Snapshots
autosave_snapshots = [s for s in snapshots if s['name'].startswith('AutoSave_')]

if not autosave_snapshots:
    print("Keine AutoSave-Snapshots gefunden.")
    sys.exit(0)

print(f"Gefunden: {len(autosave_snapshots)} AutoSave-Snapshots")
print()

# Lösche alle AutoSave-Snapshots
import sqlite3
conn = sqlite3.connect(db.db_path)
cursor = conn.cursor()

deleted_count = 0
for snap in autosave_snapshots:
    snap_id = snap['id']
    snap_name = snap['name']
    
    # Lösche Snapshot-Daten
    cursor.execute("DELETE FROM teamplanung_snapshot_daten WHERE snapshot_id = ?", (snap_id,))
    
    # Lösche Snapshot
    cursor.execute("DELETE FROM teamplanung_snapshots WHERE id = ?", (snap_id,))
    
    print(f"✓ Gelöscht: {snap_name}")
    deleted_count += 1

conn.commit()
conn.close()

print()
print(f"✅ {deleted_count} AutoSave-Snapshots wurden gelöscht!")
print()
print("Starte jetzt die App neu - es sollten keine alten Daten mehr geladen werden.")
