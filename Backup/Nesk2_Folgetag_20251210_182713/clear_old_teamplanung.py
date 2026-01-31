"""
Script zum Löschen alter Teamplanungs-Daten aus der Datenbank
Diese Daten sind veraltet und werden durch das neue Snapshot-System ersetzt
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

# Verbinde mit Datenbank
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Prüfe teamplanung Tabelle (alte Daten)
cursor.execute("SELECT COUNT(*) FROM teamplanung")
count = cursor.fetchone()[0]

print(f"📊 Tabelle 'teamplanung' (alte Daten): {count} Einträge\n")

if count > 0:
    # Zeige Beispiele
    cursor.execute("""
        SELECT zeitfenster, team_id, anzeigename, dienst_kategorie
        FROM teamplanung
        ORDER BY zeitfenster, team_id
        LIMIT 10
    """)
    
    print("📋 Beispiel-Einträge:")
    for row in cursor.fetchall():
        print(f"   {row[0]:25} | {row[1]:10} | {row[2]:20} | {row[3]}")
    
    if count > 10:
        print(f"   ... und {count - 10} weitere")
    
    # Bestätigung einholen
    print(f"\n⚠️  ACHTUNG:")
    print(f"   Diese {count} Einträge sind ALTE Daten aus der 'teamplanung' Tabelle")
    print(f"   Sie werden beim App-Start geladen und erscheinen im UI")
    print(f"   Die NEUEN Daten sind sicher in 'teamplanung_snapshots' gespeichert")
    print(f"\n   Das neue Snapshot-System nutzt separate Tabellen und ist NICHT betroffen")
    
    confirm = input(f"\n❓ Alte Daten aus 'teamplanung' Tabelle löschen? (ja/nein): ")
    
    if confirm.lower() == 'ja':
        cursor.execute("DELETE FROM teamplanung")
        conn.commit()
        deleted = cursor.rowcount
        print(f"\n✅ {deleted} alte Einträge gelöscht!")
        print(f"✅ Beim nächsten App-Start wird das UI sauber sein")
    else:
        print("\n❌ Abgebrochen - keine Änderungen")
else:
    print("✅ Tabelle ist bereits leer - keine alten Daten vorhanden")

conn.close()
