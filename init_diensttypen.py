"""
Initialisierung: Diensttypen aus JSON in Datenbank importieren
Fügt nur fehlende Diensttypen hinzu, überschreibt keine bestehenden
"""

import json
import sys
from pathlib import Path
from Database.db_handler import DatabaseHandler


def init_diensttypen():
    """Initialisiert fehlende Diensttypen in der Datenbank"""
    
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
    
    # Prüfe vorhandene Diensttypen
    existing = db.get_all_diensttypen(nur_aktive=False)
    existing_kuerzel = {dt['kuerzel'] for dt in existing}
    
    print(f"📊 Aktueller Stand: {len(existing)} Diensttypen in der Datenbank")
    if existing:
        print(f"   Vorhandene Kürzel: {', '.join(sorted(existing_kuerzel))}")
    
    # Diensttypen aus JSON importieren
    betreuer_dienste = config.get('betreuer_dienste', [])
    dispo_dienste = config.get('dispo_dienste', [])
    export_dienste = config.get('export_dienste', {})
    
    neu_count = 0
    vorhanden_count = 0
    fehler_count = 0
    sortierung = len(existing)  # Beginne mit höchster vorhandener Sortierung
    
    print("\n📥 Prüfe Diensttypen aus JSON...")
    
    # Alle export_dienste durchgehen
    for kuerzel, info in export_dienste.items():
        # Prüfe ob bereits vorhanden
        if kuerzel in existing_kuerzel:
            print(f"⏭️  {kuerzel:6} → bereits vorhanden")
            vorhanden_count += 1
            continue
        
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
            print(f"✅ {kuerzel:6} → {info.get('name'):30} ({typ}) - NEU hinzugefügt")
            neu_count += 1
        else:
            print(f"❌ {kuerzel}: Fehler beim Importieren")
            fehler_count += 1
        
        sortierung += 1
    
    # Zusammenfassung
    print(f"\n{'='*60}")
    print(f"✓ Initialisierung abgeschlossen!")
    print(f"  Bereits vorhanden: {vorhanden_count}")
    print(f"  Neu hinzugefügt: {neu_count}")
    print(f"  Fehler: {fehler_count}")
    print(f"{'='*60}")
    
    # Verifikation
    alle_dienste = db.get_all_diensttypen(nur_aktive=False)
    print(f"\n📊 Datenbank enthält jetzt {len(alle_dienste)} Diensttypen:")
    
    betreuer = [dt for dt in alle_dienste if dt['typ'] == 'betreuer']
    dispo = [dt for dt in alle_dienste if dt['typ'] == 'dispo']
    
    print(f"   - {len(betreuer)} Betreuer: {', '.join([dt['kuerzel'] for dt in betreuer])}")
    print(f"   - {len(dispo)} Disponenten: {', '.join([dt['kuerzel'] for dt in dispo])}")
    
    return True


if __name__ == '__main__':
    print("="*60)
    print("DIENSTTYPEN INITIALISIERUNG")
    print("="*60)
    print()
    
    success = init_diensttypen()
    
    if success:
        print("\n✅ Diensttypen erfolgreich initialisiert!")
        sys.exit(0)
    else:
        print("\n❌ Fehler bei der Initialisierung!")
        sys.exit(1)
