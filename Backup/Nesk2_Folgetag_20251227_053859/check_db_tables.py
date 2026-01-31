"""
Detaillierte Prüfung der Datenbank-Tabellen
"""
from Database.db_handler import DatabaseHandler

db = DatabaseHandler()
conn = db._get_connection()
cursor = conn.cursor()

print("=" * 80)
print("🔍 DATENBANK-ANALYSE")
print("=" * 80)

# 1. Prüfe teamplanung_snapshots Tabelle
print("\n📋 Tabelle: teamplanung_snapshots")
print("-" * 80)
cursor.execute("SELECT * FROM teamplanung_snapshots")
snapshots = cursor.fetchall()

if snapshots:
    print(f"✓ {len(snapshots)} Snapshot(s) gefunden:\n")
    for snap in snapshots:
        print(f"  ID: {snap[0]}")
        print(f"  Name: {snap[1]}")
        print(f"  Datum: {snap[2]}")
        print(f"  Excel: {snap[3]}")
        print(f"  Beschreibung: {snap[4]}")
        print(f"  Erstellt: {snap[-1]}")
        print()
else:
    print("❌ Keine Snapshots gefunden!")

# 2. Prüfe teamplanung_snapshot_daten Tabelle
print("\n📊 Tabelle: teamplanung_snapshot_daten")
print("-" * 80)
cursor.execute("SELECT * FROM teamplanung_snapshot_daten")
daten = cursor.fetchall()

if daten:
    print(f"✓ {len(daten)} Datensatz/sätze gefunden:\n")
    for d in daten:
        print(f"  ID: {d[0]}")
        print(f"  Snapshot-ID: {d[1]}")
        print(f"  Zeitfenster: {d[2]}")
        print(f"  Team: {d[3]}")
        print(f"  Anzeigename: {d[4]}")
        print(f"  Kategorie: {d[5]}")
        print(f"  Start: {d[6]} -> Ende: {d[7]}")
        print(f"  Mitarbeiter-ID: {d[8]}")
        print()
else:
    print("❌ Keine Daten gefunden!")

# 3. Zusammenfassung
print("\n" + "=" * 80)
print("📈 ZUSAMMENFASSUNG")
print("=" * 80)
print(f"Snapshots: {len(snapshots)}")
print(f"Datensätze: {len(daten)}")

if len(snapshots) > 0 and len(daten) == 0:
    print("\n⚠️ PROBLEM ERKANNT:")
    print("  Es existieren Snapshots, aber keine zugehörigen Daten!")
    print("  Das bedeutet:")
    print("    - Snapshot-Metadaten werden gespeichert ✓")
    print("    - Teamplanung-Daten werden NICHT gespeichert ✗")

conn.close()
