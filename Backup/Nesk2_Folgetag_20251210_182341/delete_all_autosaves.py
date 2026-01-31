"""
Löscht alle AutoSave-Snapshots aus der Datenbank
"""
import sqlite3
from pathlib import Path

# Pfad zur Datenbank
db_path = Path(__file__).parent / "Database" / "nesk.db"

print(f"📍 Datenbank: {db_path}\n")

# Verbinde mit Datenbank
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Zähle AutoSave Snapshots
cursor.execute("""
    SELECT COUNT(*) 
    FROM teamplanung_snapshots 
    WHERE name LIKE 'AutoSave_%'
""")
autosave_count = cursor.fetchone()[0]

print(f"📊 Gefundene AutoSave-Snapshots: {autosave_count}")

if autosave_count > 0:
    # Hole AutoSave IDs
    cursor.execute("""
        SELECT id, name, erstellt_am 
        FROM teamplanung_snapshots 
        WHERE name LIKE 'AutoSave_%'
        ORDER BY erstellt_am DESC
        LIMIT 5
    """)
    
    print("\n📋 Beispiele:")
    for row in cursor.fetchall():
        print(f"   ID {row[0]}: {row[1]} ({row[2]})")
    
    # Lösche Snapshot-Daten
    cursor.execute("""
        DELETE FROM teamplanung_snapshot_daten
        WHERE snapshot_id IN (
            SELECT id FROM teamplanung_snapshots WHERE name LIKE 'AutoSave_%'
        )
    """)
    daten_deleted = cursor.rowcount
    
    # Lösche Snapshots
    cursor.execute("DELETE FROM teamplanung_snapshots WHERE name LIKE 'AutoSave_%'")
    snapshots_deleted = cursor.rowcount
    
    conn.commit()
    
    print(f"\n✅ {snapshots_deleted} AutoSave-Snapshots gelöscht")
    print(f"✅ {daten_deleted} Snapshot-Daten-Einträge gelöscht")
    print("\n📌 Jetzt können Sie neu starten:")
    print("   1. Gesamtplanung öffnen")
    print("   2. Dienstplan laden")
    print("   3. Teams einteilen")
    print("   4. Fenster schließen (AutoSave)")
    print("   5. Excel-Export sollte dann funktionieren")
else:
    print("✅ Keine AutoSave-Snapshots vorhanden")

conn.close()
