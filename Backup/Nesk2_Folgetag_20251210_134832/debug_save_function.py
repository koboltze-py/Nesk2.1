"""
Debug-Script um die save_teamplanung_snapshot Funktion zu testen
"""
from Database.db_handler import DatabaseHandler
from datetime import datetime

db = DatabaseHandler()

# Simuliere realistische Teamplanung-Daten
test_data = {
    'name': 'Debug Test Snapshot',
    'dienstplan_datum': '2025-12-10',
    'teamplanung_daten': {
        'tagdienst_vormittag': [
            {
                'team_id': 'vorfeld',
                'anzeigename': 'Max Mustermann',
                'dienst_kategorie': 'T',
                'start_zeit': '06:00:00',
                'end_zeit': '14:00:00',
                'mitarbeiter_id': 1
            }
        ],
        'nachtschicht_frueh': [
            {
                'team_id': 'terminal',
                'anzeigename': 'Maria Schmidt',
                'dienst_kategorie': 'T',
                'start_zeit': '22:00:00',
                'end_zeit': '06:00:00',
                'mitarbeiter_id': 2
            }
        ]
    },
    'toggle_zustaende': {
        'tag_vorfeld': 1,
        'tag_terminal': 1,
        'nacht_vorfeld': 1
    },
    'excel_datei': 'Test_Dienstplan_10.12.2025.xlsx',
    'beschreibung': f"Debug Test - {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
}

print("=" * 70)
print("🔍 DEBUG: Teste save_teamplanung_snapshot Funktion")
print("=" * 70)

print("\n📋 Eingabe-Daten:")
print(f"  Name: {test_data['name']}")
print(f"  Datum: {test_data['dienstplan_datum']}")
print(f"  Teamplanung Keys: {list(test_data['teamplanung_daten'].keys())}")
print(f"  Toggle-Zustände: {len(test_data['toggle_zustaende'])} Einträge")
print(f"  Excel-Datei: {test_data['excel_datei']}")

try:
    print("\n⏳ Rufe db.save_teamplanung_snapshot auf...")
    snapshot_id = db.save_teamplanung_snapshot(**test_data)
    
    if snapshot_id:
        print(f"\n✅ Snapshot erfolgreich gespeichert! ID: {snapshot_id}")
        
        # Lade und zeige gespeicherten Snapshot
        print("\n📥 Lade gespeicherten Snapshot zurück...")
        snapshots = db.get_all_teamplanung_snapshots()
        
        if snapshots:
            print(f"\n📊 Anzahl Snapshots in DB: {len(snapshots)}")
            for snap in snapshots:
                print(f"\n  ✓ Snapshot ID {snap['id']}:")
                print(f"    Name: {snap['name']}")
                print(f"    Datum: {snap['dienstplan_datum']}")
                print(f"    Excel: {snap.get('excel_datei', 'N/A')}")
                print(f"    Mitarbeiter: {len(snap.get('teamplanung_daten', {}))} Einträge")
        else:
            print("\n⚠️ WARNUNG: Snapshot wurde gespeichert, aber get_all findet keine Daten!")
    else:
        print("\n❌ FEHLER: save_teamplanung_snapshot gab None zurück!")
        
except Exception as e:
    print(f"\n❌ EXCEPTION beim Speichern:")
    print(f"   Typ: {type(e).__name__}")
    print(f"   Message: {str(e)}")
    import traceback
    print("\n📋 Full Traceback:")
    traceback.print_exc()

print("\n" + "=" * 70)
