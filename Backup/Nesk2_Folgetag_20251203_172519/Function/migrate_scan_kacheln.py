"""
Migration: Fügt cc und anhang_ordner Spalten zur scan_kacheln Tabelle hinzu
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'Database'))

import sqlite3

def migrate_scan_kacheln():
    """Fügt neue Spalten hinzu"""
    conn = sqlite3.connect('Database/nesk.db')
    cursor = conn.cursor()
    
    # Prüfe ob Spalten bereits existieren
    cursor.execute("PRAGMA table_info(scan_kacheln)")
    columns = [row[1] for row in cursor.fetchall()]
    
    if 'cc' not in columns:
        print("Füge Spalte 'cc' hinzu...")
        cursor.execute("ALTER TABLE scan_kacheln ADD COLUMN cc TEXT")
        print("✅ Spalte 'cc' hinzugefügt")
    else:
        print("⚠️ Spalte 'cc' existiert bereits")
    
    if 'anhang_ordner' not in columns:
        print("Füge Spalte 'anhang_ordner' hinzu...")
        cursor.execute("ALTER TABLE scan_kacheln ADD COLUMN anhang_ordner TEXT")
        print("✅ Spalte 'anhang_ordner' hinzugefügt")
    else:
        print("⚠️ Spalte 'anhang_ordner' existiert bereits")
    
    conn.commit()
    conn.close()
    print("\n✅ Migration abgeschlossen")

if __name__ == "__main__":
    migrate_scan_kacheln()
