"""
Migriert die Ereignis-Tabelle um ein 'erledigt' Feld
"""

import sqlite3
from pathlib import Path

# Pfad zur Datenbank
db_path = Path(__file__).parent / "nesk.db"

def migrate():
    print("Starte Migration für Ereignis-Tabelle...")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Prüfe ob Spalte bereits existiert
        cursor.execute("PRAGMA table_info(ereignisse)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'erledigt' not in columns:
            # Spalte hinzufügen
            cursor.execute("""
                ALTER TABLE ereignisse 
                ADD COLUMN erledigt INTEGER DEFAULT 0
            """)
            print("✅ Spalte 'erledigt' hinzugefügt")
        else:
            print("ℹ️  Spalte 'erledigt' existiert bereits")
        
        if 'erledigt_am' not in columns:
            # Spalte für Erledigt-Zeitstempel
            cursor.execute("""
                ALTER TABLE ereignisse 
                ADD COLUMN erledigt_am TEXT
            """)
            print("✅ Spalte 'erledigt_am' hinzugefügt")
        else:
            print("ℹ️  Spalte 'erledigt_am' existiert bereits")
        
        conn.commit()
        print("\n✅ Migration erfolgreich abgeschlossen!")
        
    except Exception as e:
        print(f"❌ Fehler bei der Migration: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
