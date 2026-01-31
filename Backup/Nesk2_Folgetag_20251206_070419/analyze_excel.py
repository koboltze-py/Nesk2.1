import openpyxl

wb = openpyxl.load_workbook(r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Sonderaufgaben\Sonderaufgaben.xlsx')
ws = wb.active

print('=== Excel Struktur ===')
for i, row in enumerate(list(ws.iter_rows(max_row=25)), 1):
    values = []
    for cell in row:
        if cell.value:
            values.append(str(cell.value)[:50])
        else:
            values.append('')
    print(f'Zeile {i}: {values}')
