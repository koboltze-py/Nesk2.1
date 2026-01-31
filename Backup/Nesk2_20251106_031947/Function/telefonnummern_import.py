"""
Excel Import für Telefonnummern in SQL-Datenbank
Einmaliger Import der bestehenden Excel-Daten
"""
import sys
from pathlib import Path

# Füge Root-Verzeichnis zum Python-Path hinzu
sys.path.insert(0, str(Path(__file__).parent.parent))

from Function.telefonnummern_parser import TelefonnummernParser


def import_telefonnummern_from_excel(db_handler, tel_pfad, wichtige_pfad):
    """
    Importiert Telefonnummern aus Excel-Dateien in die SQL-Datenbank
    
    Args:
        db_handler: DatabaseHandler Instanz
        tel_pfad: Pfad zur Telefonnummern FKB.xlsx
        wichtige_pfad: Pfad zur wichtige Tel nummern.xlsx
    
    Returns:
        dict mit Statistiken (anzahl_normale, anzahl_wichtige, fehler)
    """
    stats = {
        'anzahl_normale': 0,
        'anzahl_wichtige': 0,
        'fehler': []
    }
    
    # Import normale Telefonnummern
    if Path(tel_pfad).exists():
        try:
            parser = TelefonnummernParser(tel_pfad, wichtige_pfad)
            result = parser.parse()
            
            if result['success']:
                # Import Check-In Groups
                for group in result['checkin_groups']:
                    gruppe_name = group['name']
                    for nummer_data in group['numbers']:
                        try:
                            name = nummer_data.get('name') or nummer_data.get('cic', 'Unbekannt')
                            nummer = nummer_data.get('nummer', '')
                            cic = nummer_data.get('cic')
                            
                            db_handler.add_telefonnummer(
                                gruppe=gruppe_name,
                                name=name,
                                nummer=nummer,
                                cic=cic,
                                gate=None,
                                typ='normal'
                            )
                            stats['anzahl_normale'] += 1
                        except Exception as e:
                            stats['fehler'].append(f"Fehler bei {name}: {str(e)}")
                
                # Import Gate Groups
                for group in result['gate_groups']:
                    gruppe_name = group['name']
                    for nummer_data in group['numbers']:
                        try:
                            name = nummer_data.get('name') or nummer_data.get('gate', 'Unbekannt')
                            nummer = nummer_data.get('nummer', '')
                            gate = nummer_data.get('gate')
                            
                            db_handler.add_telefonnummer(
                                gruppe=gruppe_name,
                                name=name,
                                nummer=nummer,
                                cic=None,
                                gate=gate,
                                typ='normal'
                            )
                            stats['anzahl_normale'] += 1
                        except Exception as e:
                            stats['fehler'].append(f"Fehler bei {name}: {str(e)}")
                
                # Import wichtige Nummern
                if result['wichtige_group']:
                    for nummer_data in result['wichtige_group']['numbers']:
                        try:
                            name = nummer_data.get('name', 'Unbekannt')
                            nummer = nummer_data.get('nummer', '')
                            
                            db_handler.add_wichtige_telefonnummer(name, nummer)
                            stats['anzahl_wichtige'] += 1
                        except Exception as e:
                            # Duplikate ignorieren
                            if 'UNIQUE constraint failed' not in str(e):
                                stats['fehler'].append(f"Fehler bei wichtige Nummer {name}: {str(e)}")
            else:
                stats['fehler'].append(f"Parser-Fehler: {result['error']}")
                        
        except Exception as e:
            stats['fehler'].append(f"Fehler beim Laden: {str(e)}")
    
    return stats


if __name__ == "__main__":
    # Test des Imports
    from Database.db_handler import DatabaseHandler
    
    db = DatabaseHandler()
    
    tel_pfad = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\Telefonnummern FKB.xlsx'
    wichtige_pfad = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Telefonnummern\wichtige Tel nummern.xlsx'
    
    print("Starte Import...")
    stats = import_telefonnummern_from_excel(db, tel_pfad, wichtige_pfad)
    
    print(f"\n✅ Import abgeschlossen:")
    print(f"   - Normale Nummern: {stats['anzahl_normale']}")
    print(f"   - Wichtige Nummern: {stats['anzahl_wichtige']}")
    if stats['fehler']:
        print(f"   - Fehler: {len(stats['fehler'])}")
        for fehler in stats['fehler'][:5]:  # Zeige erste 5 Fehler
            print(f"     • {fehler}")
