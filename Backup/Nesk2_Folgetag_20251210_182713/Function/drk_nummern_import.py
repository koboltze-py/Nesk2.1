"""
Import DRK Nummern aus Excel in SQL-Datenbank
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'Database'))

import openpyxl
from db_handler import DatabaseHandler

def import_drk_nummern():
    """Importiert DRK Nummern aus wichtige Tel nummern.xlsx"""
    
    excel_path = os.path.join(os.path.dirname(__file__), '..', 'Daten', 'Telefonnummern', 'wichtige Tel nummern.xlsx')
    
    if not os.path.exists(excel_path):
        print(f"❌ Excel-Datei nicht gefunden: {excel_path}")
        return
    
    print(f"📂 Lade DRK Nummern aus: {excel_path}")
    
    # Excel laden
    wb = openpyxl.load_workbook(excel_path)
    ws = wb.active
    
    db = DatabaseHandler()
    
    # DRK Nummern sammeln (Zeilen 3-11 haben DRK in Spalte A)
    drk_nummern = []
    
    for row in ws.iter_rows(min_row=3, max_row=11, values_only=True):
        abt = row[0]  # Spalte A: Abt.
        name = row[1]  # Spalte B: Name
        tel = row[2]   # Spalte C: Tel.
        
        if abt and 'DRK' in str(abt) and name and tel:
            # Bereinige Name und Telefonnummer
            name_clean = str(name).strip()
            tel_clean = str(tel).strip()
            
            drk_nummern.append({
                'name': name_clean,
                'nummer': tel_clean
            })
    
    print(f"\n📊 Gefundene DRK Nummern: {len(drk_nummern)}")
    
    if not drk_nummern:
        print("⚠️ Keine DRK Nummern gefunden!")
        return
    
    # In Datenbank einfügen
    imported_count = 0
    for idx, entry in enumerate(drk_nummern, 1):
        try:
            # Füge in telefonnummern Tabelle ein mit gruppe='DRK Nummern'
            result = db.add_telefonnummer(
                gruppe='DRK Nummern',
                name=entry['name'],
                nummer=entry['nummer'],
                cic='',
                gate='',
                typ='DRK'
            )
            
            if result:
                print(f"✅ {entry['name']}: {entry['nummer']}")
                imported_count += 1
            else:
                print(f"⚠️ Übersprungen (bereits vorhanden): {entry['name']}")
        except Exception as e:
            print(f"❌ Fehler bei {entry['name']}: {e}")
    
    print(f"\n✅ Import abgeschlossen: {imported_count}/{len(drk_nummern)} DRK Nummern importiert")

if __name__ == "__main__":
    import_drk_nummern()
