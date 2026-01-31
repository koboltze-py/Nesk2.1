"""Findet alle Service Points in Sonderaufgaben.xlsx"""
import openpyxl

wb = openpyxl.load_workbook(r"Daten\Sonderaufgaben\Sonderaufgaben.xlsx")
ws = wb.active

print("Suche nach Service Points:\n")

for row_idx in range(1, 25):
    cell_a = ws.cell(row_idx, 1)
    if cell_a.value and isinstance(cell_a.value, str):
        val = str(cell_a.value).strip()
        if any(keyword in val.upper() for keyword in ['TERMINAL', 'SERVICE', 'SP ', 'C72', 'T1', 'T2']):
            print(f"Zeile {row_idx}: {val}")
            # Zeige alle Werte in dieser Zeile
            row_values = []
            for col_idx in range(1, 8):
                cell_val = ws.cell(row_idx, col_idx).value
                if cell_val:
                    col_letter = openpyxl.utils.get_column_letter(col_idx)
                    row_values.append(f"{col_letter}={cell_val}")
            print(f"         {' | '.join(row_values)}")
            print()
