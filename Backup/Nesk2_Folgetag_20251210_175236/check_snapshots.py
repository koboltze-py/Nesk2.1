from Database.db_handler import DatabaseHandler

db = DatabaseHandler()
snapshots = db.get_all_teamplanung_snapshots()

print(f"\n{'='*60}")
print(f"Anzahl gespeicherter Teamplanungs-Snapshots: {len(snapshots)}")
print(f"{'='*60}\n")

if snapshots:
    for s in snapshots:
        print(f"ID: {s['id']}")
        print(f"  Name: {s['name']}")
        print(f"  Datum: {s['dienstplan_datum']}")
        print(f"  Excel-Datei: {s.get('excel_datei', 'N/A')}")
        print(f"  Beschreibung: {s.get('beschreibung', 'N/A')}")
        print()
else:
    print("❌ Keine Snapshots gefunden!")
    print("\nMögliche Ursachen:")
    print("  - Es wurde noch keine Teamplanung gespeichert")
    print("  - Die Tabelle 'teamplanung_snapshots' existiert nicht")
