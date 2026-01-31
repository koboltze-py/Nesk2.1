"""
Migration: Fügt datei_mtime Feld zur dienstplaene Tabelle hinzu
Ermöglicht automatisches Neu-Laden bei Dateiänderungen
"""
import sqlite3
import os
from pathlib import Path

# Datenbankpfad ermitteln
if 'ONEDRIVE' in os.environ:
    onedrive_path = Path(os.environ['ONEDRIVE'])
else:
    onedrive_path = Path.home() / 'OneDrive'

db_path = onedrive_path / 'Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26' / 'Nesk' / 'Nesk2' / 'Database' / 'nesk.db'

if not db_path.exists():
    # Fallback: Lokale Datenbank
    db_path = Path(__file__).parent / 'nesk.db'

print(f"📂 Datenbank: {db_path}")

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

# Prüfe ob Spalte bereits existiert
cursor.execute("PRAGMA table_info(dienstplaene)")
columns = [col[1] for col in cursor.fetchall()]

if 'datei_mtime' not in columns:
    print("➕ Füge Spalte 'datei_mtime' hinzu...")
    cursor.execute("""
        ALTER TABLE dienstplaene 
        ADD COLUMN datei_mtime REAL
    """)
    conn.commit()
    print("✅ Spalte erfolgreich hinzugefügt!")
    
    # Aktualisiere bestehende Einträge mit aktueller mtime
    cursor.execute("SELECT id, pfad FROM dienstplaene WHERE pfad IS NOT NULL")
    dienstplaene = cursor.fetchall()
    
    updated = 0
    for dp_id, pfad in dienstplaene:
        if pfad and os.path.exists(pfad):
            mtime = os.path.getmtime(pfad)
            cursor.execute("UPDATE dienstplaene SET datei_mtime = ? WHERE id = ?", (mtime, dp_id))
            updated += 1
    
    conn.commit()
    print(f"✅ {updated} bestehende Dienstpläne mit mtime aktualisiert")
else:
    print("ℹ️  Spalte 'datei_mtime' existiert bereits")

conn.close()
print("✅ Migration abgeschlossen!")
