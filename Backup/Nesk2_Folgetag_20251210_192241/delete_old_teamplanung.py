"""
Löscht automatisch alte Teamplanungs-Daten aus der Datenbank
"""
import sqlite3
from pathlib import Path

# Pfad zur Datenbank
db_path = Path(__file__).parent / "Database" / "nesk.db"

if not db_path.exists():
    print(f"❌ Datenbank nicht gefunden: {db_path}")
    exit(1)

print(f"📍 Datenbank: {db_path}\n")

# Verbinde mit Datenbank
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Prüfe teamplanung Tabelle
cursor.execute("SELECT COUNT(*) FROM teamplanung")
count = cursor.fetchone()[0]

print(f"📊 Tabelle 'teamplanung' (alte Daten): {count} Einträge")

if count > 0:
    # Zeige einige Beispiele
    cursor.execute("""
        SELECT zeitfenster, team_id, anzeigename, dienst_kategorie
        FROM teamplanung
        ORDER BY zeitfenster, team_id
        LIMIT 5
    """)
    
    print("\n📋 Beispiel-Einträge:")
    for row in cursor.fetchall():
        print(f"   {row[0]:25} | {row[1]:10} | {row[2]:20} | {row[3]}")
    
    if count > 5:
        print(f"   ... und {count - 5} weitere\n")
    
    # Lösche automatisch
    print("🗑️  Lösche alte Daten...")
    cursor.execute("DELETE FROM teamplanung")
    conn.commit()
    
    deleted = cursor.rowcount
    print(f"\n✅ {deleted} alte Einträge gelöscht!")
    print(f"✅ Beim nächsten App-Start wird das UI sauber sein")
    print(f"✅ Ihre Snapshots in 'teamplanung_snapshots' sind NICHT betroffen")
else:
    print("✅ Tabelle ist bereits leer - keine alten Daten vorhanden")

conn.close()
