import openpyxl
from pathlib import Path

excel_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\12_Dezember\26.12.2025.xlsx'

print(f"Prüfe Excel: {excel_path}")
print(f"Datei existiert: {Path(excel_path).exists()}")
print()

wb = openpyxl.load_workbook(excel_path)
ws = wb.active

print(f"Sheet name: {ws.title}")
print()

# Prüfe die relevanten Zellen
print("Zellen B5-B20:")
for row in range(5, 21):
    cell = ws[f'B{row}']
    print(f"B{row}: '{cell.value}' (Typ: {type(cell.value).__name__})")

print("\nZellen C5-C20:")
for row in range(5, 21):
    cell = ws[f'C{row}']
    print(f"C{row}: '{cell.value}' (Typ: {type(cell.value).__name__})")

print("\nZellen D5-D20:")
for row in range(5, 21):
    cell = ws[f'D{row}']
    print(f"D{row}: '{cell.value}' (Typ: {type(cell.value).__name__})")

print("\nSuche nach 'Disponenten' und 'Betreuer':")
for row in range(1, 30):
    for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
        cell = ws[f'{col}{row}']
        if cell.value and isinstance(cell.value, str):
            if 'disponenten' in cell.value.lower() or 'betreuer' in cell.value.lower():
                print(f"{col}{row}: '{cell.value}'")

print("\n\nAlle Zeilen 1-10 (komplette erste Zeile):")
for row in range(1, 11):
    row_data = []
    for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
        cell = ws[f'{col}{row}']
        row_data.append(f"{col}:{cell.value}")
    print(f"Zeile {row}: {' | '.join(row_data)}")

print("\n\nSuche nach 'NAME' und 'DIENST' Header:")
for row in range(1, 20):
    for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
        cell = ws[f'{col}{row}']
        if cell.value and isinstance(cell.value, str):
            value_upper = cell.value.strip().upper()
            if value_upper in ['NAME', 'DIENST', 'BEGINN', 'ENDE']:
                print(f"{col}{row}: '{cell.value}' -> {value_upper}")

wb.close()
