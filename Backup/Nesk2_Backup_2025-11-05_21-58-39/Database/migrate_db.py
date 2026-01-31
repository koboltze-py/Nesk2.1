"""
Datenbank-Migration: Fügt kategorie-Spalte und fahrzeug_status_historie-Tabelle hinzu
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "nesk.db"

def migrate():
    """Führt die Migration durch"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("Starte Datenbank-Migration...")
    
    # 1. Prüfe ob kategorie-Spalte existiert
    cursor.execute("PRAGMA table_info(fahrzeuge)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'kategorie' not in columns:
        print("✓ Füge Spalte 'kategorie' zur Tabelle 'fahrzeuge' hinzu...")
        cursor.execute("ALTER TABLE fahrzeuge ADD COLUMN kategorie TEXT DEFAULT 'einsatz'")
        print("  → Spalte 'kategorie' hinzugefügt")
    else:
        print("✓ Spalte 'kategorie' existiert bereits")
    
    # 2. Aktualisiere bestehende Status-Werte
    cursor.execute("SELECT id, status FROM fahrzeuge")
    fahrzeuge = cursor.fetchall()
    
    status_mapping = {
        'verfuegbar': 'fahrbereit',
        'im_einsatz': 'fahrbereit',
    }
    
    updated = 0
    for fzg_id, status in fahrzeuge:
        if status in status_mapping:
            new_status = status_mapping[status]
            cursor.execute("UPDATE fahrzeuge SET status = ? WHERE id = ?", (new_status, fzg_id))
            updated += 1
    
    if updated > 0:
        print(f"✓ {updated} Fahrzeug-Status aktualisiert (verfuegbar/im_einsatz → fahrbereit)")
    
    # 3. Prüfe ob fahrzeug_status_historie-Tabelle existiert
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='fahrzeug_status_historie'")
    if not cursor.fetchone():
        print("✓ Erstelle Tabelle 'fahrzeug_status_historie'...")
        cursor.execute("""
            CREATE TABLE fahrzeug_status_historie (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fahrzeug_id INTEGER NOT NULL,
                datum DATE NOT NULL,
                status TEXT NOT NULL,
                notiz TEXT,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (fahrzeug_id) REFERENCES fahrzeuge(id),
                UNIQUE(fahrzeug_id, datum)
            )
        """)
        print("  → Tabelle 'fahrzeug_status_historie' erstellt")
    else:
        print("✓ Tabelle 'fahrzeug_status_historie' existiert bereits")
    
    conn.commit()
    conn.close()
    
    print("\n✅ Migration erfolgreich abgeschlossen!")

if __name__ == "__main__":
    migrate()
