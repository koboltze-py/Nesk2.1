"""Test-Script für Parser mit dynamischen Spalten"""
from Function.dienstplan_parser import DienstplanParser

# Test 1: 01.11.2025.xlsx (funktioniert)
print("=" * 60)
print("TEST 1: 01.11.2025.xlsx (sollte funktionieren)")
print("=" * 60)
parser1 = DienstplanParser(r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\11_November\01.11.2025.xlsx')
result1 = parser1.parse()
print(f"Success: {result1['success']}")
print(f"Betreuer: {len(result1['betreuer'])}")
print(f"Dispo: {len(result1['dispo'])}")
print(f"Kranke: {len(result1['kranke'])}")
print(f"\nErste 3 Betreuer mit Zeiten:")
for p in result1['betreuer'][:3]:
    print(f"  {p['anzeigename']} ({p['dienst_kategorie']}): {p['start_zeit']} - {p['end_zeit']}")

# Test 2: 03.11.2025.xlsx (hatte Probleme)
print("\n" + "=" * 60)
print("TEST 2: 03.11.2025.xlsx (hatte vorher KEINE Zeiten)")
print("=" * 60)
parser2 = DienstplanParser(r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\11_November\03.11.2025.xlsx')
result2 = parser2.parse()
print(f"Success: {result2['success']}")
print(f"Betreuer: {len(result2['betreuer'])}")
print(f"Dispo: {len(result2['dispo'])}")
print(f"Kranke: {len(result2['kranke'])}")
print(f"\nErste 3 Betreuer mit Zeiten:")
for p in result2['betreuer'][:3]:
    print(f"  {p['anzeigename']} ({p['dienst_kategorie']}): {p['start_zeit']} - {p['end_zeit']}")

print("\n" + "=" * 60)
print("✓ Test abgeschlossen")
print("=" * 60)
