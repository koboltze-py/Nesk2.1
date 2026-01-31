"""Test Parser für wichtige Tel nummern"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from Function.telefonnummern_parser import TelefonnummernParser

def test_parser():
    tel_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx'
    wichtige_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\wichtige Tel nummern.xlsx'
    
    parser = TelefonnummernParser(tel_path, wichtige_path)
    result = parser.parse()
    
    if not result['success']:
        print(f"❌ Fehler: {result['error']}")
        return
    
    print("✅ Parser erfolgreich\n")
    
    # Wichtige Nummern
    if result.get('wichtige_group'):
        wichtig = result['wichtige_group']
        print(f"⚠️ {wichtig['name']}")
        print(f"   {wichtig['description']}")
        print(f"   {len(wichtig['numbers'])} Nummern\n")
        
        for entry in wichtig['numbers'][:5]:  # Erste 5 zeigen
            print(f"   [{entry['abt']}] {entry['name']}")
            print(f"      📞 {entry['tel']}")
            if entry.get('email'):
                print(f"      ✉️  {entry['email']}")
            print()
    else:
        print("❌ Keine wichtigen Nummern gefunden\n")
    
    # Statistik
    total_checkin = sum(len(g['numbers']) for g in result['checkin_groups'])
    total_gate = sum(len(g['numbers']) for g in result['gate_groups'])
    total_wichtig = len(result['wichtige_group']['numbers']) if result.get('wichtige_group') else 0
    
    print(f"📊 Statistik:")
    print(f"   Check-In: {total_checkin} Nummern")
    print(f"   Gates: {total_gate} Nummern")
    print(f"   Wichtige: {total_wichtig} Nummern")
    print(f"   GESAMT: {total_checkin + total_gate + total_wichtig} Nummern")

if __name__ == '__main__':
    test_parser()
