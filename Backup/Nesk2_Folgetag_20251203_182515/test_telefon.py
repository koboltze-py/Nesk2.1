"""Test-Script für Telefonnummern-Parser"""
from Function.telefonnummern_parser import TelefonnummernParser

print("=" * 80)
print("TELEFONNUMMERN-PARSER TEST")
print("=" * 80)

tel_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx'

parser = TelefonnummernParser(tel_path)
result = parser.parse()

if result['success']:
    print("\n✅ Parser erfolgreich!\n")
    
    # Check-In Gruppen
    print("📋 CHECK-IN GRUPPEN:")
    print("-" * 80)
    for group in result['checkin_groups']:
        print(f"\n{group['name']} ({group['description']})")
        print(f"  Farbe: {group['color_config']['bg']}")
        print(f"  Anzahl Nummern: {len(group['numbers'])}")
        print(f"  Erste 3 Nummern:")
        for num in group['numbers'][:3]:
            if 'cic' in num:
                print(f"    {num['cic']}: {num['nummer']}")
    
    # Gate Gruppen
    print("\n\n🚪 GATE & INTERNE GRUPPEN:")
    print("-" * 80)
    for group in result['gate_groups']:
        print(f"\n{group['name']} ({group['description']})")
        print(f"  Farbe: {group['color_config']['bg']}")
        print(f"  Anzahl Nummern: {len(group['numbers'])}")
        print(f"  Erste 3 Nummern:")
        for num in group['numbers'][:3]:
            if 'gate' in num:
                print(f"    {num['gate']}: {num['nummer']}")
            elif 'name' in num:
                print(f"    {num['name']}: {num['nummer']}")
else:
    print(f"\n❌ Fehler: {result['error']}")

print("\n" + "=" * 80)
