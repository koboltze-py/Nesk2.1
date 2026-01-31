import openpyxl
from pathlib import Path

# Test Dienstplan einlesen
dienstplan_path = r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne"

# Suche ersten verfügbaren Dienstplan
dienstplan_dir = Path(dienstplan_path)
if dienstplan_dir.exists():
    files = list(dienstplan_dir.glob("*.xlsx"))
    if files:
        print(f"Gefunden: {len(files)} Dienstpläne")
        print(f"Teste mit: {files[0].name}")
        
        wb = openpyxl.load_workbook(str(files[0]), data_only=False)
        ws = wb.active
        
        mitarbeiter = []
        bulmor = []
        
        for row_idx in range(1, min(50, ws.max_row + 1)):
            for col_idx in range(1, 8):
                cell = ws.cell(row=row_idx, column=col_idx)
                
                if cell.value and isinstance(cell.value, str):
                    name = str(cell.value).strip()
                    
                    if len(name) >= 3 and any(c.isalpha() for c in name):
                        skip_words = ['name', 'mitarbeiter', 'datum', 'uhrzeit', 'von', 'bis', 
                                    'dienst', 'schicht', 'pause', 'station', 'terminal', 'funktion']
                        if any(word in name.lower() for word in skip_words):
                            continue
                        
                        is_bulmor = False
                        if cell.fill and cell.fill.start_color:
                            try:
                                color = cell.fill.start_color.rgb
                                if color and isinstance(color, str) and len(color) >= 6:
                                    if len(color) == 8:
                                        color = color[2:]
                                    
                                    r = int(color[0:2], 16)
                                    g = int(color[2:4], 16)
                                    b = int(color[4:6], 16)
                                    
                                    if r > 200 and g > 200 and b < 100:
                                        is_bulmor = True
                                        print(f"  Bulmor erkannt: {name} (RGB: {r},{g},{b})")
                            except:
                                pass
                        
                        if name not in mitarbeiter:
                            mitarbeiter.append(name)
                            if is_bulmor:
                                bulmor.append(name)
        
        print(f"\n✅ {len(mitarbeiter)} Mitarbeiter gefunden:")
        for ma in mitarbeiter:
            print(f"  - {ma}")
        
        print(f"\n🚗 {len(bulmor)} Bulmor-Fahrer:")
        for bf in bulmor:
            print(f"  - {bf}")
    else:
        print("Keine Excel-Dateien gefunden!")
else:
    print("Dienstplan-Ordner nicht gefunden!")
