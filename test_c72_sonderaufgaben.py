"""
Test der MP C72 Sonderaufgaben-Funktionalität

Dieser Test simuliert das Speichern von MP C72 Einträgen
und prüft, ob sie korrekt in die Excel-Datei geschrieben werden.
"""

import openpyxl
from pathlib import Path
from shutil import copy2
from datetime import datetime

print("="*80)
print("TEST: MP C72 Sonderaufgaben-Speicherung")
print("="*80)

# Pfade
template_path = Path(r"Daten\Sonderaufgaben\Sonderaufgaben.xlsx")
test_output = Path(r"Daten\Sonderaufgaben\TEST_C72_Sonderaufgaben.xlsx")

# Template kopieren
if template_path.exists():
    copy2(str(template_path), str(test_output))
    print(f"✓ Template kopiert nach: {test_output.name}\n")
else:
    print(f"✗ Template nicht gefunden: {template_path}")
    exit(1)

# Excel laden
wb = openpyxl.load_workbook(str(test_output))
ws = wb.active

# Test-Daten für MP C72 eintragen
test_data = {
    "C72_06_12": "Schmidt",
    "C72_12_18": "Müller",
    "C72_18_00": "Weber",
    "C72_00_06": "Fischer"
}

# Mapping (wie im Code)
service_mappings = {
    "C72_06_12": (16, 3),  # Zeile 16, Spalte C
    "C72_12_18": (16, 4),  # Zeile 16, Spalte D
    "C72_18_00": (16, 5),  # Zeile 16, Spalte E
    "C72_00_06": (16, 6)   # Zeile 16, Spalte F
}

print("Schreibe Test-Daten:")
for key, value in test_data.items():
    row, col = service_mappings[key]
    ws.cell(row=row, column=col, value=value)
    col_letter = openpyxl.utils.get_column_letter(col)
    print(f"  {key}: '{value}' -> Zeile {row}, Spalte {col_letter}")

# Datum eintragen
datum_heute = datetime.now().strftime('%d.%m.%Y')
ws.cell(row=2, column=1, value=datum_heute)
print(f"\nDatum eingetragen: {datum_heute}")

# Speichern
wb.save(str(test_output))
print(f"\n✓ Datei gespeichert: {test_output}")

# Verifikation: Datei wieder öffnen und prüfen
print("\n" + "="*80)
print("VERIFIKATION: Gespeicherte Daten auslesen")
print("="*80)

wb_verify = openpyxl.load_workbook(str(test_output))
ws_verify = wb_verify.active

print(f"\nZeile 16 (SP C72):")
print(f"  A: {ws_verify.cell(16, 1).value}")
print(f"  C (06-12 Uhr): {ws_verify.cell(16, 3).value}")
print(f"  D (12-18 Uhr): {ws_verify.cell(16, 4).value}")
print(f"  E (18-00 Uhr): {ws_verify.cell(16, 5).value}")
print(f"  F (00-06 Uhr): {ws_verify.cell(16, 6).value}")

# Prüfe ob alle Werte korrekt sind
alle_korrekt = True
for key, expected_value in test_data.items():
    row, col = service_mappings[key]
    actual_value = ws_verify.cell(row, col).value
    if actual_value == expected_value:
        print(f"✓ {key}: '{expected_value}' korrekt gespeichert")
    else:
        print(f"✗ {key}: Erwartet '{expected_value}', gefunden '{actual_value}'")
        alle_korrekt = False

print("\n" + "="*80)
if alle_korrekt:
    print("✓ TEST ERFOLGREICH - Alle MP C72 Daten korrekt gespeichert!")
else:
    print("✗ TEST FEHLGESCHLAGEN - Einige Daten wurden nicht korrekt gespeichert")
print("="*80)

print(f"\nTest-Datei: {test_output}")
print("Sie können diese Datei öffnen und manuell prüfen.")
