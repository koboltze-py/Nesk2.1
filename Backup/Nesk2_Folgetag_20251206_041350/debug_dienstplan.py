"""
Debug-Script für Dienstplan-Parsing
"""
from Function.dienstplan_parser import DienstplanParser
from pathlib import Path

# Excel-Datei laden
excel_path = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\11_November\15.11.2025.xlsx"

print(f"📂 Lade Excel-Datei: {excel_path}")
print(f"   Existiert: {Path(excel_path).exists()}\n")

# Parser erstellen
parser = DienstplanParser(excel_path)

# Parsen
result = parser.parse()

# Ergebnisse anzeigen
print("=" * 80)
print("PARSE-ERGEBNIS")
print("=" * 80)
print(f"Erfolg: {result['success']}")
if not result['success']:
    print(f"❌ Fehler: {result['error']}")
else:
    print(f"\n✓ {len(result['betreuer'])} Betreuer gefunden:")
    for idx, person in enumerate(result['betreuer'], 1):
        print(f"  {idx}. {person['anzeigename']} ({person['dienst_kategorie']}) - {person.get('start_zeit', 'N/A')} bis {person.get('end_zeit', 'N/A')}")
    
    print(f"\n✓ {len(result['dispo'])} Disposition gefunden:")
    for idx, person in enumerate(result['dispo'], 1):
        print(f"  {idx}. {person['anzeigename']} ({person['dienst_kategorie']}) - {person.get('start_zeit', 'N/A')} bis {person.get('end_zeit', 'N/A')}")
    
    print(f"\n✓ {len(result['kranke'])} Kranke gefunden:")
    for idx, person in enumerate(result['kranke'], 1):
        print(f"  {idx}. {person['anzeigename']} - {person.get('start_zeit', 'N/A')} bis {person.get('end_zeit', 'N/A')}")

# Prüfe auf None-Werte bei start_zeit
print("\n" + "=" * 80)
print("PRÜFUNG AUF FEHLENDE ZEITEN")
print("=" * 80)

alle_personen = result.get('betreuer', []) + result.get('dispo', [])
personen_ohne_zeit = [p for p in alle_personen if p.get('start_zeit') is None or p.get('end_zeit') is None]

if personen_ohne_zeit:
    print(f"⚠️  {len(personen_ohne_zeit)} Personen ohne Zeitangaben gefunden:")
    for person in personen_ohne_zeit:
        print(f"   - {person['anzeigename']} ({person.get('dienst_kategorie', 'N/A')}): start={person.get('start_zeit')}, end={person.get('end_zeit')}")
else:
    print("✓ Alle Personen haben Zeitangaben")
