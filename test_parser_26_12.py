import sys
sys.path.insert(0, r'c:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2')

from Function.dienstplan_parser import DienstplanParser
from Database.db_handler import DatabaseHandler

# Datenbank laden (StandardPfad wie in der App)
db = DatabaseHandler()
print(f"Datenbank: {db.db_file}")

# Excel-Datei
excel_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\12_Dezember\26.12.2025.xlsx'

print("=" * 80)
print("DIENSTPLAN-PARSER TEST")
print("=" * 80)
print(f"\nExcel: {excel_path}")
print()

# Parser erstellen
parser = DienstplanParser(excel_path, db=db)

# Parsen
result = parser.parse()

print("\n" + "=" * 80)
print("PARSER-ERGEBNIS:")
print("=" * 80)
print(f"\nErfolgreich: {result['success']}")
print(f"Fehler: {result.get('error', 'Kein Fehler')}")
print()
print(f"Anzahl Betreuer: {len(result['betreuer'])}")
print(f"Anzahl Disponenten: {len(result['dispo'])}")
print(f"Anzahl Kranke: {len(result['kranke'])}")
print()

if result['betreuer']:
    print("\nBETREUER:")
    for idx, person in enumerate(result['betreuer'], 1):
        print(f"  {idx}. {person.get('anzeigename', 'N/A')} - {person.get('dienst_kategorie', 'N/A')} ({person.get('beginn', 'N/A')} - {person.get('ende', 'N/A')})")

if result['dispo']:
    print("\nDISPONENTEN:")
    for idx, person in enumerate(result['dispo'], 1):
        print(f"  {idx}. {person.get('anzeigename', 'N/A')} - {person.get('dienst_kategorie', 'N/A')} ({person.get('beginn', 'N/A')} - {person.get('ende', 'N/A')})")

if result['kranke']:
    print("\nKRANKE:")
    for idx, person in enumerate(result['kranke'], 1):
        print(f"  {idx}. {person.get('anzeigename', 'N/A')} - Krank")

if result.get('unbekannte_dienste'):
    print(f"\n⚠️ Unbekannte Dienste: {result['unbekannte_dienste']}")
