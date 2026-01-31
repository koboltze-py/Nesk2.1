"""
Migrations-Skript: Diensttypen von JSON in Datenbank
Importiert alle Diensttypen aus dienstplan_config.json in die Datenbank
"""

import json
import sys
from pathlib import Path
from Database.db_handler import DatabaseHandler


def migrate_diensttypen_to_db():
    """Migriert Diensttypen von JSON in die Datenbank"""
    
    # JSON-Datei laden
    json_path = Path(__file__).parent / 'Json' / 'dienstplan_config.json'
    
    if not json_path.exists():
        print(f"❌ Fehler: JSON-Datei nicht gefunden: {json_path}")
        return False
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except Exception as e:
        print(f"❌ Fehler beim Laden der JSON: {e}")
        return False
    
    # Datenbank-Handler initialisieren
    db = DatabaseHandler()
    
    # Prüfe ob bereits Diensttypen existieren
    existing = db.get_all_diensttypen(nur_aktive=False)
    if existing:
        print(f"⚠️  Es existieren bereits {len(existing)} Diensttypen in der Datenbank.")
        antwort = input("Sollen die vorhandenen Daten überschrieben werden? (j/n): ")
        if antwort.lower() != 'j':
            print("❌ Migration abgebrochen.")
            return False
        
        # Alle vorhandenen Diensttypen löschen
        for dt in existing:
            db.delete_diensttyp(dt['kuerzel'], soft_delete=False)
        print("✓ Vorhandene Diensttypen gelöscht")
    
    # Diensttypen aus JSON importieren
    betreuer_dienste = config.get('betreuer_dienste', [])
    dispo_dienste = config.get('dispo_dienste', [])
    export_dienste = config.get('export_dienste', {})
    
    erfolg_count = 0
    fehler_count = 0
    sortierung = 0
    
    print("\n📥 Importiere Diensttypen...")
    
    # Alle export_dienste durchgehen
    for kuerzel, info in export_dienste.items():
        # Bestimme Typ
        if kuerzel in betreuer_dienste:
            typ = 'betreuer'
        elif kuerzel in dispo_dienste:
            typ = 'dispo'
        else:
            # Fallback: Wenn nicht explizit zugeordnet, als betreuer behandeln
            typ = 'betreuer'
            print(f"⚠️  {kuerzel}: Typ nicht eindeutig, setze auf 'betreuer'")
        
        # In Datenbank einfügen
        diensttyp_id = db.add_diensttyp(
            kuerzel=kuerzel,
            name=info.get('name', kuerzel),
            typ=typ,
            exportieren=info.get('exportieren', True),
            uhrzeit_anzeigen=info.get('uhrzeit_anzeigen', True),
            beschreibung=info.get('beschreibung', ''),
            sortierung=sortierung,
            aktiv=True
        )
        
        if diensttyp_id:
            print(f"✓ {kuerzel:6} → {info.get('name'):30} ({typ})")
            erfolg_count += 1
        else:
            print(f"❌ {kuerzel}: Fehler beim Importieren")
            fehler_count += 1
        
        sortierung += 1
    
    # Zusammenfassung
    print(f"\n{'='*60}")
    print(f"✓ Migration abgeschlossen!")
    print(f"  Erfolgreich importiert: {erfolg_count}")
    print(f"  Fehler: {fehler_count}")
    print(f"{'='*60}")
    
    # Verifikation
    alle_dienste = db.get_all_diensttypen()
    print(f"\n📊 Datenbank enthält jetzt {len(alle_dienste)} Diensttypen:")
    
    betreuer = db.get_diensttypen_by_typ('betreuer')
    dispo = db.get_diensttypen_by_typ('dispo')
    
    print(f"  - Betreuer: {len(betreuer)} ({', '.join(betreuer)})")
    print(f"  - Dispo: {len(dispo)} ({', '.join(dispo)})")
    
    return True


if __name__ == "__main__":
    print("="*60)
    print("NESK2 - Diensttypen Migration")
    print("JSON → Datenbank")
    print("="*60)
    print()
    
    erfolg = migrate_diensttypen_to_db()
    
    if erfolg:
        print("\n✅ Migration erfolgreich abgeschlossen!")
        print("\n💡 Nächste Schritte:")
        print("   1. Starten Sie die Anwendung neu")
        print("   2. Gehen Sie zu Einstellungen → Dienst-Typen")
        print("   3. Verifizieren Sie, dass alle Dienste korrekt angezeigt werden")
        print("\n⚠️  Die JSON-Datei wird nicht mehr verwendet.")
        print("   Sie können sie als Backup behalten.")
    else:
        print("\n❌ Migration fehlgeschlagen!")
        sys.exit(1)
