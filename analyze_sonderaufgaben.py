"""Analysiert Sonderaufgaben.xlsx um MP C72 Struktur zu verstehen"""
import openpyxl
from pathlib import Path

excel_path = Path(r"c:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Sonderaufgaben\Sonderaufgaben.xlsx")

print(f"Öffne: {excel_path}\n")

wb = openpyxl.load_workbook(excel_path, data_only=False)
ws = wb.active

print(f"Sheet Name: {ws.title}")
print(f"Max Row: {ws.max_row}, Max Column: {ws.max_column}\n")

print("=" * 80)
print("ALLE ZELLENINHALTE (erste 30 Zeilen):")
print("=" * 80)

for row_idx in range(1, min(31, ws.max_row + 1)):
    row_data = []
    for col_idx in range(1, min(10, ws.max_column + 1)):  # Erste 10 Spalten
        cell = ws.cell(row=row_idx, column=col_idx)
        value = cell.value
        if value:
            # Zeige Spalte (Buchstabe) und Wert
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_data.append(f"{col_letter}: {value}")
    
    if row_data:
        print(f"Zeile {row_idx:2d}: {' | '.join(row_data)}")

print("\n" + "=" * 80)
print("SUCHE NACH 'MP C72':")
print("=" * 80)

for row_idx in range(1, ws.max_row + 1):
    for col_idx in range(1, ws.max_column + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        if cell.value and isinstance(cell.value, str):
            if 'MP C72' in cell.value.upper() or 'MPC72' in cell.value.upper() or 'C72' in cell.value.upper():
                col_letter = openpyxl.utils.get_column_letter(col_idx)
                print(f"Gefunden in {col_letter}{row_idx}: {cell.value}")

print("\n" + "=" * 80)
print("SUCHE NACH UHRZEITEN:")
print("=" * 80)

for row_idx in range(1, ws.max_row + 1):
    for col_idx in range(1, ws.max_column + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        if cell.value and isinstance(cell.value, str):
            val = str(cell.value)
            if any(time in val for time in ['06-12', '12-18', '18-00', '00-06', '6-12', '0-6']):
                col_letter = openpyxl.utils.get_column_letter(col_idx)
                print(f"{col_letter}{row_idx}: {val}")
