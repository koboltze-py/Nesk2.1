import sqlite3
import os

dbs = ['Database/nesk.db', 'Database/Nesk2.db']

for db_path in dbs:
    if not os.path.exists(db_path):
        print(f"❌ {db_path} existiert nicht")
        continue
    
    print(f"\n{'='*60}")
    print(f"📊 Datenbank: {db_path}")
    print(f"{'='*60}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Prüfe ob Tabelle existiert
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='teamplanung'")
    if not cursor.fetchone():
        print("❌ Tabelle 'teamplanung' existiert nicht")
        conn.close()
        continue
    
    # Zähle Einträge
    cursor.execute("SELECT COUNT(*) FROM teamplanung")
    count = cursor.fetchone()[0]
    print(f"📈 {count} Einträge in 'teamplanung'")
    
    if count > 0:
        # Zeige erste 5 Einträge
        cursor.execute("SELECT zeitfenster, team_id, anzeigename FROM teamplanung LIMIT 5")
        print("\n📋 Erste 5 Einträge:")
        for row in cursor.fetchall():
            print(f"  - {row[0]} / {row[1]} / {row[2]}")
        
        # Frage ob löschen
        print(f"\n⚠️ Lösche ALLE {count} Einträge? (wird direkt durchgeführt)")
        cursor.execute("DELETE FROM teamplanung")
        conn.commit()
        print(f"✅ {count} Einträge gelöscht!")
    
    conn.close()
