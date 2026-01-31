from Database.db_handler import DatabaseHandler
from datetime import datetime

db = DatabaseHandler()

# Test-Daten erstellen
test_snapshot = {
    'name': 'Test Snapshot',
    'dienstplan_datum': '2025-12-10',
    'teamplanung_daten': {
        'nachtdienst_frueh': [
            {
                'team_id': 'vorfeld',
                'anzeigename': 'Test',
                'dienst_kategorie': 'T',
                'start_zeit': '22:00:00',
                'end_zeit': '06:00:00',
                'mitarbeiter_id': 1
            }
        ]
    },
    'toggle_zustaende': {
        'nacht_vorfeld': 1,
        'nacht_terminal': 1
    },
    'excel_datei': 'Test_Dienstplan.xlsx',
    'beschreibung': f"Test Snapshot erstellt am {datetime.now().strftime('%d.%m.%Y %H:%M')}"
}

print("Erstelle Test-Snapshot...")
snapshot_id = db.save_teamplanung_snapshot(**test_snapshot)

if snapshot_id:
    print(f"✅ Test-Snapshot erfolgreich gespeichert! ID: {snapshot_id}")
    
    # Lade alle Snapshots
    snapshots = db.get_all_teamplanung_snapshots()
    print(f"\n📊 Anzahl Snapshots in DB: {len(snapshots)}")
    
    for s in snapshots:
        print(f"\n  ID: {s['id']}")
        print(f"  Name: {s['name']}")
        print(f"  Datum: {s['dienstplan_datum']}")
        print(f"  Excel: {s.get('excel_datei', 'N/A')}")
else:
    print("❌ Fehler beim Speichern des Test-Snapshots!")
