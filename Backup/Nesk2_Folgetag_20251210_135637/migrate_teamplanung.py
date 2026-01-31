"""
Migration script: Split teamplanung.json into separate Tag/Nacht files
"""
import json
import os
from datetime import datetime

def migrate_teamplanung():
    """Migriere alte teamplanung.json in getrennte Tag/Nacht-Dateien"""
    
    old_json_path = "Json/teamplanung.json"
    tagdienst_json_path = "Json/teamplanung_tagdienst.json"
    nachtdienst_json_path = "Json/teamplanung_nachtdienst.json"
    
    # Prüfe ob alte Datei existiert
    if not os.path.exists(old_json_path):
        print("❌ Keine alte teamplanung.json gefunden - Migration nicht nötig")
        return
    
    # Prüfe ob neue Dateien bereits existieren
    if os.path.exists(tagdienst_json_path) and os.path.exists(nachtdienst_json_path):
        print("⚠️  Neue JSON-Dateien existieren bereits")
        response = input("Soll die Migration trotzdem durchgeführt werden? (j/n): ")
        if response.lower() != 'j':
            print("Migration abgebrochen")
            return
    
    # Lade alte Daten
    print("📂 Lade alte teamplanung.json...")
    try:
        with open(old_json_path, 'r', encoding='utf-8') as f:
            old_data = json.load(f)
    except Exception as e:
        print(f"❌ Fehler beim Laden: {e}")
        return
    
    # Split in Tag/Nacht
    tagdienst_data = {
        "tagdienst_vormittag": old_data.get("tagdienst_vormittag", {}),
        "tagdienst_nachmittag": old_data.get("tagdienst_nachmittag", {}),
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    nachtdienst_data = {
        "nachtdienst_frueh": old_data.get("nachtdienst_frueh", {}),
        "nachtdienst_spaet": old_data.get("nachtdienst_spaet", {}),
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Zeige Übersicht
    print("\n📊 Daten-Übersicht:")
    print(f"  Tagdienst Vormittag: {sum(len(v) for v in tagdienst_data['tagdienst_vormittag'].values())} Mitarbeiter")
    print(f"  Tagdienst Nachmittag: {sum(len(v) for v in tagdienst_data['tagdienst_nachmittag'].values())} Mitarbeiter")
    print(f"  Nachtdienst Früh: {sum(len(v) for v in nachtdienst_data['nachtdienst_frueh'].values())} Mitarbeiter")
    print(f"  Nachtdienst Spät: {sum(len(v) for v in nachtdienst_data['nachtdienst_spaet'].values())} Mitarbeiter")
    
    # Speichere neue Dateien
    print("\n💾 Speichere neue JSON-Dateien...")
    try:
        with open(tagdienst_json_path, 'w', encoding='utf-8') as f:
            json.dump(tagdienst_data, f, ensure_ascii=False, indent=2)
        print(f"  ✅ {tagdienst_json_path}")
        
        with open(nachtdienst_json_path, 'w', encoding='utf-8') as f:
            json.dump(nachtdienst_data, f, ensure_ascii=False, indent=2)
        print(f"  ✅ {nachtdienst_json_path}")
    except Exception as e:
        print(f"❌ Fehler beim Speichern: {e}")
        return
    
    # Erstelle Backup der alten Datei
    backup_path = f"Json/teamplanung.json.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    try:
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(old_data, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Backup erstellt: {backup_path}")
    except Exception as e:
        print(f"⚠️  Konnte kein Backup erstellen: {e}")
    
    print("\n✅ Migration erfolgreich abgeschlossen!")
    print("   Die alte teamplanung.json kann jetzt gelöscht werden.")

if __name__ == "__main__":
    print("=" * 60)
    print("Migration: teamplanung.json → Tag/Nacht getrennt")
    print("=" * 60)
    migrate_teamplanung()
