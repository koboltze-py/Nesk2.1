import openpyxl
from pathlib import Path

# Beispiel-Dienstplan laden
dienstplan_path = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne"

# Suche eine xlsx-Datei
dienstplan_dir = Path(dienstplan_path)
if dienstplan_dir.exists():
    xlsx_files = list(dienstplan_dir.glob("*.xlsx"))
    if xlsx_files:
        print(f"Analysiere: {xlsx_files[0].name}\n")
        
        wb = openpyxl.load_workbook(xlsx_files[0], data_only=False)
        ws = wb.active
        
        print(f"Aktives Sheet: {ws.title}")
        print(f"Max Zeilen: {ws.max_row}, Max Spalten: {ws.max_column}\n")
        
        print("=" * 80)
        print("ERSTE 15 ZEILEN (Spalten A-H):")
        print("=" * 80)
        
        for row_idx in range(1, min(16, ws.max_row + 1)):
            row_data = []
            for col_idx in range(1, 9):  # A-H
                cell = ws.cell(row=row_idx, column=col_idx)
                
                # Zellenfarbe prüfen
                color_info = ""
                if cell.fill and cell.fill.start_color:
                    try:
                        color = cell.fill.start_color.rgb
                        if color and isinstance(color, str) and len(color) >= 6:
                            if len(color) == 8:
                                color = color[2:]
                            r = int(color[0:2], 16)
                            g = int(color[2:4], 16)
                            b = int(color[4:6], 16)
                            color_info = f" [RGB:{r},{g},{b}]"
                    except:
                        pass
                
                value = cell.value if cell.value else ""
                row_data.append(f"{value}{color_info}")
            
            col_labels = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
            print(f"\nZeile {row_idx}:")
            for label, data in zip(col_labels, row_data):
                if data:
                    print(f"  {label}: {data}")
        
        print("\n" + "=" * 80)
        print("SUCHE NACH 'T' UND 'N' IN DEN ERSTEN 20 ZEILEN:")
        print("=" * 80)
        
        for row_idx in range(1, min(21, ws.max_row + 1)):
            for col_idx in range(1, 10):
                cell = ws.cell(row=row_idx, column=col_idx)
                if cell.value and isinstance(cell.value, str):
                    val = str(cell.value).strip().upper()
                    if val in ['T', 'N']:
                        col_letter = openpyxl.utils.get_column_letter(col_idx)
                        print(f"  Zeile {row_idx}, Spalte {col_letter}: '{val}'")
    else:
        print("Keine .xlsx Dateien im Dienstplan-Ordner gefunden")
else:
    print(f"Ordner nicht gefunden: {dienstplan_path}")
