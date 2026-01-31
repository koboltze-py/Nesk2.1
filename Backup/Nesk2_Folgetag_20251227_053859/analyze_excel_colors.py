import openpyxl

# Lade Excel-Datei
wb = openpyxl.load_workbook('Daten/Teamteilung/Tagesaufteilung Mitarbeiter.xlsx')
ws = wb.active

print("=== Alle Farbcodes in der Excel-Datei ===\n")

colors_found = set()

# Scanne alle Zeilen
for i in range(1, min(60, ws.max_row + 1)):
    for col in range(1, 10):
        cell = ws.cell(i, col)
        if cell.fill and cell.fill.start_color and cell.fill.start_color.rgb:
            color = str(cell.fill.start_color.rgb)
            if color != '00000000' and color not in colors_found:
                colors_found.add(color)
                name = ws.cell(i, 3).value if col != 3 else cell.value
                print(f"Zeile {i}, Spalte {col}: {name} | Farbe: {color}")

print(f"\n=== Zusammenfassung: {len(colors_found)} verschiedene Farben gefunden ===")
for color in sorted(colors_found):
    print(f"  - {color}")
