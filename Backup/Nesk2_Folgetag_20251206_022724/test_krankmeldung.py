import openpyxl
from datetime import datetime
from pathlib import Path

# Excel-Datei öffnen
excel_pfad = Path(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\03_Krankmeldungen\11_Krankmeldung_Digital November.xlsm")

print(f"📂 Öffne Datei: {excel_pfad.name}")
wb = openpyxl.load_workbook(excel_pfad, keep_vba=True)
ws = wb.active

print(f"📊 Sheet: {ws.title}")
print(f"📏 Max Row vor Eintrag: {ws.max_row}")

# Nächste freie Zeile finden
zeile = 2
while ws.cell(zeile, 1).value is not None:
    zeile += 1

print(f"✍️  Schreibe in Zeile: {zeile}")

# Test-Daten
heute = datetime.now()
meldender = "TEST, User"
von_dt = datetime(2025, 11, 5)
bis_dt = datetime(2025, 11, 5)
uhrzeit_obj = datetime.strptime("14:30", "%H:%M").time()
angenommen = "TEST Agent"
bemerkung = "Test-Eintrag"

print(f"📝 Daten:")
print(f"   A (Datum): {heute}")
print(f"   B (Meldender): {meldender}")
print(f"   C (Von): {von_dt}")
print(f"   D (Bis): {bis_dt}")
print(f"   E (Uhrzeit): {uhrzeit_obj}")
print(f"   F (Angenommen): {angenommen}")
print(f"   G (Bemerkung): {bemerkung}")

# Daten eintragen
ws.cell(zeile, 1, heute)
ws.cell(zeile, 2, meldender)
ws.cell(zeile, 3, von_dt)
ws.cell(zeile, 4, bis_dt)
ws.cell(zeile, 5, uhrzeit_obj)
ws.cell(zeile, 6, angenommen)
ws.cell(zeile, 7, bemerkung)

print(f"\n💾 Speichere...")
wb.save(excel_pfad)
wb.close()

print(f"✅ Erfolgreich gespeichert!")

# Verifizierung
print(f"\n🔍 Verifizierung...")
wb2 = openpyxl.load_workbook(excel_pfad, keep_vba=True)
ws2 = wb2.active
print(f"📏 Max Row nach Eintrag: {ws2.max_row}")
print(f"📋 Zeile {zeile}: {[ws2.cell(zeile, j).value for j in range(1, 8)]}")
wb2.close()
