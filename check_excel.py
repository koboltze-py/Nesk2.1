import openpyxl

file_path = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\11_November\06.11.2025.xlsx"

wb = openpyxl.load_workbook(file_path, data_only=True)
ws = wb.active

print("Header (Zeile 4):")
for i in range(1, 12):
    value = ws.cell(4, i).value
    print(f"  Spalte {i}: '{value}'")

print("\n\nErste 15 Daten-Zeilen:")
for row_idx in range(5, 20):
    name = ws.cell(row_idx, 4).value
    dienst = ws.cell(row_idx, 5).value
    beginn = ws.cell(row_idx, 8).value
    ende = ws.cell(row_idx, 9).value
    
    # Prüfe Farbe
    dienst_cell = ws.cell(row_idx, 5)
    color = "keine"
    if hasattr(dienst_cell, 'fill') and dienst_cell.fill:
        fill = dienst_cell.fill
        if fill.patternType in ['solid', 'solidFill']:
            fgColor = fill.fgColor
            if hasattr(fgColor, 'rgb') and fgColor.rgb:
                color = str(fgColor.rgb)
    
    print(f"Zeile {row_idx}: Name='{name}', Dienst='{dienst}', Beginn={beginn}, Ende={ende}, Farbe={color}")

wb.close()
