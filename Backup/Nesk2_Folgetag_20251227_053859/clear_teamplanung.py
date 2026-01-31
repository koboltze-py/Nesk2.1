"""
Löscht alle gespeicherten Teamplanungen aus der Datenbank
"""
import sqlite3
import os

# Pfad zur Datenbank
db_path = os.path.join(os.path.dirname(__file__), 'Database', 'Nesk2.db')

# Prüfe ob Datei existiert
if not os.path.exists(db_path):
    print(f"❌ Datenbank nicht gefunden: {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Zähle Einträge VOR dem Löschen
    cursor.execute("SELECT COUNT(*) FROM teamplanung")
    count_before = cursor.fetchone()[0]
    print(f"📊 Vor dem Löschen: {count_before} Einträge")
    
    # Lösche alle Einträge aus teamplanung
    cursor.execute("DELETE FROM teamplanung")
    conn.commit()
    
    # Zähle Einträge NACH dem Löschen
    cursor.execute("SELECT COUNT(*) FROM teamplanung")
    count_after = cursor.fetchone()[0]
    
    print(f"✅ {count_before - count_after} Einträge gelöscht!")
    print(f"   Verbleibende Einträge: {count_after}")
    
    if count_after == 0:
        print("\n🎉 Datenbank ist jetzt leer - beim nächsten Start werden keine alten Planungen geladen")
    
except Exception as e:
    print(f"❌ Fehler: {e}")
    import traceback
    traceback.print_exc()
finally:
    conn.close()
