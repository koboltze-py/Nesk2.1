"""Test-Script um Bulmorfahrer-Daten zu analysieren"""
import sys
from pathlib import Path

# Füge den Projektpfad hinzu
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from Function.dienstplan_parser import DienstplanParser
from datetime import datetime

# Teste mit aktueller Excel-Datei
excel_pfad = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\11_November\27.11.2025.xlsx"

print("=" * 80)
print("TESTE BULMORFAHRER-ERKENNUNG")
print("=" * 80)
print(f"\nExcel-Datei: {excel_pfad}\n")

try:
    parser = DienstplanParser(excel_pfad)
    ergebnis = parser.parse()
    
    if not ergebnis.get('success', False):
        print(f"❌ Fehler beim Parsen: {ergebnis.get('error', 'Unbekannter Fehler')}")
        sys.exit(1)
    
    # Alle Listen zusammenführen
    betreuer = ergebnis.get('betreuer', [])
    dispo = ergebnis.get('dispo', [])
    kranke = ergebnis.get('kranke', [])
    mitarbeiter = betreuer + dispo + kranke
    
    print(f"✓ {len(mitarbeiter)} Mitarbeiter gefunden ({len(betreuer)} Betreuer, {len(dispo)} Dispo, {len(kranke)} Krank)\n")
    
    # Prüfe jeden Mitarbeiter
    bulmorfahrer_count = 0
    gelbe_count = 0
    
    for person in mitarbeiter:
        name = person.get('anzeigename', 'Unbekannt')
        dienst_kat = person.get('dienst_kategorie', '-')
        ist_bulmorfahrer = person.get('ist_bulmorfahrer', False)
        dienst_farbe = person.get('dienst_farbe')
        dienst_farbe_hex = person.get('dienst_farbe_hex')
        zeilen_farbe = person.get('zeilen_farbe')
        
        # Zeige Details für jeden Mitarbeiter
        print(f"{name:<20} {dienst_kat:<5}", end="")
        
        if ist_bulmorfahrer:
            print(f" ✓ BULMORFAHRER", end="")
            bulmorfahrer_count += 1
        
        if dienst_farbe == 'yellow':
            print(f" 🟡 GELB", end="")
            gelbe_count += 1
        
        if dienst_farbe_hex and 'FFFF00' in str(dienst_farbe_hex).upper():
            print(f" hex=FFFF00", end="")
        elif dienst_farbe_hex:
            print(f" hex={dienst_farbe_hex}", end="")
        
        if zeilen_farbe:
            print(f" zeile={zeilen_farbe}", end="")
        
        print()  # Neue Zeile
    
    print(f"\n" + "=" * 80)
    print(f"ZUSAMMENFASSUNG:")
    print(f"  - {bulmorfahrer_count} mit ist_bulmorfahrer=True")
    print(f"  - {gelbe_count} mit dienst_farbe='yellow'")
    print("=" * 80)
    
except Exception as e:
    print(f"❌ Fehler: {e}")
    import traceback
    traceback.print_exc()
