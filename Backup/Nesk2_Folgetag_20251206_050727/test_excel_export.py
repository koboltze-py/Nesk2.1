"""Test Excel Export"""
import openpyxl
import shutil
import json
from pathlib import Path
from datetime import datetime

# Teste JSON Laden
json_path = Path("Json/teamplanung.json")
print(f"JSON existiert: {json_path.exists()}")

if json_path.exists():
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"\n=== JSON Inhalt ===")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    
    # Teste Vorlage
    vorlage = "Daten/Teamteilung/Tagesaufteilung Mitarbeiter.xlsx"
    print(f"\n=== Vorlage ===")
    print(f"Vorlage existiert: {Path(vorlage).exists()}")
    
    if Path(vorlage).exists():
        # Test-Export
        test_path = f"Daten/Teamteilung/TEST_Export_{datetime.now().strftime('%H%M%S')}.xlsx"
        shutil.copy(vorlage, test_path)
        
        wb = openpyxl.load_workbook(test_path)
        ws = wb.active
        
        print(f"\n=== Zeilen-Bereiche in Vorlage ===")
        print(f"Terminal: Zeilen 7-11")
        print(f"Vorfeld: Zeilen 16-20")
        print(f"C72: Zeilen 23-25")
        print(f"Bulmor: Zeilen 28-31")
        print(f"Springer: Zeilen 34-37")
        
        # Teste Schreiben in Spalte B (Tagdienst Vormittag)
        if 'tagdienst_vormittag' in data:
            print(f"\n=== Tagdienst Vormittag ===")
            zeitfenster = data['tagdienst_vormittag']
            
            for team_name in ['terminal', 'vorfeld', 'c72', 'bulmor', 'springer']:
                if team_name in zeitfenster and zeitfenster[team_name]:
                    print(f"\n{team_name.upper()}: {len(zeitfenster[team_name])} Mitarbeiter")
                    for ma in zeitfenster[team_name]:
                        print(f"  - {ma.get('anzeigename', 'N/A')}")
                else:
                    print(f"\n{team_name.upper()}: leer")
            
            # Schreibe Terminal
            row = 7
            if 'terminal' in zeitfenster:
                for ma in zeitfenster['terminal']:
                    name = ma.get('anzeigename', '')
                    if name:
                        ws[f'B{row}'] = name
                        print(f"Geschrieben: B{row} = {name}")
                        row += 1
        
        wb.save(test_path)
        wb.close()
        print(f"\n✅ Test-Export erstellt: {test_path}")
        
        # Öffne Test-Datei
        import os
        os.startfile(test_path)

else:
    print("❌ JSON-Datei nicht gefunden!")
