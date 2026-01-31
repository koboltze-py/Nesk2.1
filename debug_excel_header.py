import openpyxl

excel_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\12_Dezember\26.12.2025.xlsx'

wb = openpyxl.load_workbook(excel_path)
ws = wb.active

print("Header-Zeile 4 (A-M):")
for col_idx, col in enumerate(['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M'], start=0):
    cell = ws[f'{col}4']
    print(f"{col}4 (Index {col_idx}): '{cell.value}'")

print("\n\nDatenzeile 6 (A-M):")
for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M']:
    cell = ws[f'{col}6']
    print(f"{col}6: '{cell.value}' (Typ: {type(cell.value).__name__})")

wb.close()
