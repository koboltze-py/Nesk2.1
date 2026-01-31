import openpyxl

# Lade Excel-Datei
wb = openpyxl.load_workbook('Daten/Teamteilung/Tagesaufteilung Mitarbeiter.xlsx')
ws = wb.active

print("=== Suche nach gelb hinterlegten Mitarbeitern (Bulmorfahrer) ===\n")

# Scanne alle Zeilen ab Zeile 5 (nach Header)
for i in range(5, min(60, ws.max_row + 1)):
    name_cell = ws.cell(i, 3)  # Spalte C (Name)
    
    if name_cell.value:
        # Prüfe ob Zelle farbig hinterlegt ist
        fill = name_cell.fill
        if fill and fill.start_color and fill.start_color.rgb:
            color = str(fill.start_color.rgb)
            # Gelb hat typischerweise RGB-Werte wie FFFFFF00 oder FFFF00
            if 'FFFF' in color.upper():
                print(f"✓ Zeile {i}: {name_cell.value} | Farbe: {color}")

print("\n=== Prüfe auch andere Spalten ===\n")

# Manchmal ist die Farbe in anderen Spalten
for i in range(5, min(60, ws.max_row + 1)):
    name = ws.cell(i, 3).value
    if not name:
        continue
    
    # Prüfe mehrere Spalten
    for col in [1, 2, 3, 4]:
        cell = ws.cell(i, col)
        if cell.fill and cell.fill.start_color and cell.fill.start_color.rgb:
            color = str(cell.fill.start_color.rgb)
            if 'FFFF' in color.upper() or color in ['FFFFFF00', 'FFFF00', 'FFFFFF66']:
                print(f"✓ Zeile {i}, Spalte {col}: {name} | Farbe: {color}")
                break
