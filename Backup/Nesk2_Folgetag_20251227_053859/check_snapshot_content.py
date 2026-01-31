"""
Prüft die gespeicherten Snapshots in der Datenbank
"""
import sqlite3
from pathlib import Path

db_path = Path(__file__).parent / "Database" / "nesk.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Hole neuesten AutoSave
cursor.execute("""
    SELECT id, name, erstellt_am 
    FROM teamplanung_snapshots 
    WHERE name LIKE 'AutoSave_%'
    ORDER BY erstellt_am DESC
    LIMIT 1
""")

snapshot = cursor.fetchone()

if snapshot:
    snapshot_id, name, erstellt = snapshot
    print(f"✅ Neuester AutoSave gefunden:")
    print(f"   ID: {snapshot_id}")
    print(f"   Name: {name}")
    print(f"   Erstellt: {erstellt}\n")
    
    # Zähle Daten-Einträge
    cursor.execute("""
        SELECT zeitfenster, COUNT(*) 
        FROM teamplanung_snapshot_daten 
        WHERE snapshot_id = ?
        GROUP BY zeitfenster
    """, (snapshot_id,))
    
    daten = cursor.fetchall()
    
    if daten:
        print("📊 Gespeicherte Daten:")
        for zeitfenster, count in daten:
            print(f"   {zeitfenster}: {count} Mitarbeiter")
        
        # Zeige Beispiel-Daten
        cursor.execute("""
            SELECT zeitfenster, team_id, anzeigename
            FROM teamplanung_snapshot_daten
            WHERE snapshot_id = ?
            LIMIT 10
        """, (snapshot_id,))
        
        print("\n📋 Beispiel-Einträge:")
        for row in cursor.fetchall():
            print(f"   {row[0]:25} | {row[1]:10} | {row[2]}")
    else:
        print("❌ PROBLEM: Snapshot existiert, aber KEINE Daten darin!")
        print("   Der Snapshot wurde ohne Mitarbeiter-Zuweisungen gespeichert")
else:
    print("❌ Kein AutoSave-Snapshot gefunden!")

conn.close()
