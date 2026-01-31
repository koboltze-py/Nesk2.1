"""
Migration: JSON-Teamplanung → Datenbank
Verschiebt alle existierenden Teamplanungen von JSON-Dateien in die Datenbank
"""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from Database.db_handler import DatabaseHandler

def migrate_teamplanung():
    """Migriert Teamplanung von JSON in Datenbank"""
    print("=" * 60)
    print("MIGRATION: JSON → Datenbank")
    print("=" * 60)
    
    db = DatabaseHandler()
    
    # Pfade zu JSON-Dateien
    tagdienst_json = Path("Json/teamplanung_tagdienst.json")
    nachtdienst_json = Path("Json/teamplanung_nachtdienst.json")
    
    migrated_count = 0
    
    # Tagdienst-Daten migrieren
    if tagdienst_json.exists():
        print(f"\n📂 Lade {tagdienst_json}...")
        try:
            with open(tagdienst_json, 'r', encoding='utf-8') as f:
                tagdienst_data = json.load(f)
            
            # Tagdienst Vormittag
            if 'tagdienst_vormittag' in tagdienst_data:
                vormittag_data = tagdienst_data['tagdienst_vormittag']
                count = sum(len(team) for team in vormittag_data.values())
                if count > 0:
                    db.save_teamplanung('tagdienst_vormittag', vormittag_data)
                    print(f"  ✅ Tagdienst Vormittag: {count} Mitarbeiter migriert")
                    migrated_count += count
            
            # Tagdienst Nachmittag
            if 'tagdienst_nachmittag' in tagdienst_data:
                nachmittag_data = tagdienst_data['tagdienst_nachmittag']
                count = sum(len(team) for team in nachmittag_data.values())
                if count > 0:
                    db.save_teamplanung('tagdienst_nachmittag', nachmittag_data)
                    print(f"  ✅ Tagdienst Nachmittag: {count} Mitarbeiter migriert")
                    migrated_count += count
        except Exception as e:
            print(f"  ❌ Fehler beim Migrieren von Tagdienst-Daten: {e}")
    
    # Nachtdienst-Daten migrieren
    if nachtdienst_json.exists():
        print(f"\n📂 Lade {nachtdienst_json}...")
        try:
            with open(nachtdienst_json, 'r', encoding='utf-8') as f:
                nachtdienst_data = json.load(f)
            
            # Nachtdienst Früh
            if 'nachtdienst_frueh' in nachtdienst_data:
                frueh_data = nachtdienst_data['nachtdienst_frueh']
                count = sum(len(team) for team in frueh_data.values())
                if count > 0:
                    db.save_teamplanung('nachtdienst_frueh', frueh_data)
                    print(f"  ✅ Nachtdienst Früh: {count} Mitarbeiter migriert")
                    migrated_count += count
            
            # Nachtdienst Spät
            if 'nachtdienst_spaet' in nachtdienst_data:
                spaet_data = nachtdienst_data['nachtdienst_spaet']
                count = sum(len(team) for team in spaet_data.values())
                if count > 0:
                    db.save_teamplanung('nachtdienst_spaet', spaet_data)
                    print(f"  ✅ Nachtdienst Spät: {count} Mitarbeiter migriert")
                    migrated_count += count
        except Exception as e:
            print(f"  ❌ Fehler beim Migrieren von Nachtdienst-Daten: {e}")
    
    # Zusammenfassung
    print("\n" + "=" * 60)
    print(f"✅ MIGRATION ABGESCHLOSSEN")
    print(f"   {migrated_count} Mitarbeiter insgesamt in Datenbank übertragen")
    print("=" * 60)
    
    # Test: Lade Daten aus Datenbank
    print("\n🔍 Verifikation - Lade Daten aus Datenbank:")
    all_data = db.load_all_teamplanung()
    for zeitfenster, data in all_data.items():
        count = sum(len(team) for team in data.values())
        if count > 0:
            print(f"  ✓ {zeitfenster}: {count} Mitarbeiter")

if __name__ == "__main__":
    migrate_teamplanung()
