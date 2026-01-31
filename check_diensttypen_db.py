import sqlite3

db_path = r'c:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Database\nesk2.db'

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Tabellen anzeigen
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tabellen in der Datenbank:")
for table in tables:
    print(f"  - {table[0]}")

print("\n" + "=" * 80)

# Prüfe ob diensttypen Tabelle existiert
if ('diensttypen',) in tables:
    cursor.execute("SELECT * FROM diensttypen")
    rows = cursor.fetchall()
    print(f"\ndiensttypen-Tabelle ({len(rows)} Einträge):")
    
    # Hole Spalten-Namen
    cursor.execute("PRAGMA table_info(diensttypen)")
    columns = cursor.fetchall()
    col_names = [col[1] for col in columns]
    print(f"Spalten: {col_names}")
    print()
    
    for row in rows:
        print(row)
else:
    print("\n⚠️ Tabelle 'diensttypen' existiert nicht!")

conn.close()
