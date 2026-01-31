import sys
sys.path.insert(0, 'Function')
sys.path.insert(0, 'Database')

from dashboard import DashboardManager

dm = DashboardManager()
data = dm.get_dienstplan_heute()

print(f"\n📊 Dienstplan vorhanden: {data['vorhanden']}")
print(f"📊 Anzahl Kranke: {len(data.get('kranke', []))}\n")

if data.get('kranke'):
    print("🤒 Kranke Mitarbeiter:")
    print("-" * 60)
    for person in data['kranke']:
        print(f"Name: {person.get('anzeigename', 'UNBEKANNT')}")
        print(f"  beginn: {person.get('beginn', 'FEHLT')}")
        print(f"  ende: {person.get('ende', 'FEHLT')}")
        print(f"  Alle Felder: {list(person.keys())}")
        print("-" * 60)
else:
    print("❌ Keine kranken Mitarbeiter gefunden")
