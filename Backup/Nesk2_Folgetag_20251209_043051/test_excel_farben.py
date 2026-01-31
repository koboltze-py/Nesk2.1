import openpyxl

# Excel-Datei öffnen
excel_path = r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\11_November\27.11.2025.xlsx'

wb = openpyxl.load_workbook(excel_path)
ws = wb.active

print("=== EXCEL STRUKTUR ===")
print(f"Worksheet Name: {ws.title}")
print(f"\nSpalten (Zeile 1):")
for cell in ws[1]:
    if cell.value:
        print(f"  {cell.coordinate}: {cell.value}")

print(f"\n=== ERSTE 30 DATENZEILEN MIT ALLEN SPALTEN ===")
for row_idx in range(2, min(32, ws.max_row + 1)):
    row = ws[row_idx]
    
    # Alle Spalten ausgeben
    values = []
    farben = []
    for cell in row[:10]:  # Erste 10 Spalten
        values.append(str(cell.value) if cell.value else "")
        
        # Farbe
        fill = cell.fill
        farbe = "keine"
        if hasattr(fill, 'fgColor') and hasattr(fill.fgColor, 'rgb'):
            if fill.fgColor.rgb:
                farbe = str(fill.fgColor.rgb)
        farben.append(farbe)
    
    # Nur Zeilen mit Inhalt
    if any(values):
        print(f"\nZeile {row_idx}:")
        print(f"  Werte: {' | '.join(values[:5])}")
        print(f"  Farben: {' | '.join(farben[:5])}")

print(f"\n=== ALLE VERWENDETEN FARBEN ===")
farben = set()
for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
    for cell in row:
        if cell.value and hasattr(cell.fill, 'fgColor') and hasattr(cell.fill.fgColor, 'rgb'):
            if cell.fill.fgColor.rgb:
                farben.add(str(cell.fill.fgColor.rgb))

for farbe in sorted(farben):
    print(f"  {farbe}")
