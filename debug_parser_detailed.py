import sys
sys.path.insert(0, r'c:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2')

import openpyxl
from Function.dienstplan_parser import DienstplanParser
from Database.db_handler import DatabaseHandler

excel_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\12_Dezember\26.12.2025.xlsx'

# Lade Excel manuell
wb = openpyxl.load_workbook(excel_path, data_only=True)
ws = wb.active

print("=" * 80)
print("DETAILLIERTER PARSER DEBUG")
print("=" * 80)

# Finde Header
print("\nSuche Header-Zeile...")
for row_idx in range(1, 10):
    row = list(ws[row_idx])
    row_values = [cell.value for cell in row]
    
    name_idx = None
    dienst_idx = None
    
    for col_idx, value in enumerate(row_values):
        if value and isinstance(value, str):
            value_upper = value.strip().upper()
            if value_upper == 'NAME':
                name_idx = col_idx
            elif value_upper == 'DIENST':
                dienst_idx = col_idx
    
    if name_idx is not None and dienst_idx is not None:
        print(f"✓ Header gefunden in Zeile {row_idx}: Name=Col {name_idx}, Dienst=Col {dienst_idx}")
        
        # Zeige die nächsten 5 Datenzeilen
        print(f"\nZeige Zeilen {row_idx+1} bis {row_idx+6}:")
        for data_row_idx in range(row_idx + 1, row_idx + 7):
            try:
                data_row = ws[data_row_idx]
                cells = [cell.value for cell in data_row]
                
                # Prüfe Länge
                print(f"\nZeile {data_row_idx}: {len(cells)} Spalten")
                print(f"  Name (Col {name_idx}): {cells[name_idx] if name_idx < len(cells) else 'OUT OF RANGE'}")
                print(f"  Dienst (Col {dienst_idx}): {cells[dienst_idx] if dienst_idx < len(cells) else 'OUT OF RANGE'}")
                
                # Prüfe ob Name gültig ist
                if name_idx < len(cells):
                    name_val = cells[name_idx]
                    print(f"  Name Typ: {type(name_val).__name__}, Wert: '{name_val}'")
                    
            except Exception as e:
                print(f"Fehler bei Zeile {data_row_idx}: {e}")
        
        break

wb.close()

print("\n" + "=" * 80)
print("Teste jetzt mit echtem Parser...")
print("=" * 80)

db = DatabaseHandler()
parser = DienstplanParser(excel_path, db=db)

try:
    result = parser.parse()
    print(f"\nErfolgreich: {result['success']}")
    if result['success']:
        print(f"Betreuer: {len(result['betreuer'])}")
        print(f"Dispo: {len(result['dispo'])}")
        print(f"Kranke: {len(result['kranke'])}")
    else:
        print(f"Fehler: {result.get('error')}")
except Exception as e:
    print(f"Exception: {e}")
    import traceback
    traceback.print_exc()
