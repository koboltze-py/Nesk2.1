"""
Zeige welche Datenbank-Datei verwendet wird
"""
from Database.db_handler import DatabaseHandler
import os

db = DatabaseHandler()

print("=" * 80)
print("📍 DATENBANK-PFAD")
print("=" * 80)
print(f"\nVerwende Datenbank: {db.db_file}")
print(f"Existiert: {os.path.exists(db.db_file)}")
print(f"Größe: {os.path.getsize(db.db_file)} Bytes")
print(f"Absoluter Pfad: {os.path.abspath(db.db_file)}")
print("=" * 80)
