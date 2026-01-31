"""
E-Mobby Fahrer Import Script
Importiert die Liste der E-Mobby-Fahrer aus mobby.txt in die Datenbank
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from Database.db_handler import DatabaseHandler


def main():
    db = DatabaseHandler()
    
    # Pfad zur mobby.txt
    mobby_file = Path(__file__).parent / 'Daten' / 'E-Mobby' / 'mobby.txt'
    
    if not mobby_file.exists():
        print(f"❌ Datei nicht gefunden: {mobby_file}")
        return
    
    print(f"📄 Importiere E-Mobby-Fahrer aus: {mobby_file}")
    print("=" * 60)
    
    result = db.import_emobby_from_file(str(mobby_file))
    
    if result['erfolg']:
        print(f"✅ Import erfolgreich!")
        print(f"   • Neu importiert: {result['importiert']}")
        print(f"   • Duplikate übersprungen: {result['duplikate']}")
        
        if result['fehler']:
            print(f"\n⚠️ Fehler bei {len(result['fehler'])} Einträgen:")
            for fehler in result['fehler']:
                print(f"   • {fehler}")
    else:
        print(f"❌ Import fehlgeschlagen: {result['fehler']}")
    
    print("\n" + "=" * 60)
    print("📊 Aktuelle E-Mobby-Fahrer in der Datenbank:")
    
    alle_fahrer = db.get_all_emobby_fahrer()
    for fahrer in alle_fahrer:
        name = fahrer['nachname']
        if fahrer['vorname_initial']:
            name += f", {fahrer['vorname_initial']}"
        print(f"   • {name}")
    
    print(f"\n   Gesamt: {len(alle_fahrer)} E-Mobby-Fahrer")


if __name__ == "__main__":
    main()
