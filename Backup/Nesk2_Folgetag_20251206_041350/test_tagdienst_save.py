"""
Test: Debug Tagdienst Speichern
"""
import json

print("=" * 60)
print("TEST: Tagdienst Speichern Debug")
print("=" * 60)

# Lese aktuelle Tagdienst-JSON
print("\n1. Aktuelle teamplanung_tagdienst.json:")
try:
    with open('Json/teamplanung_tagdienst.json', 'r', encoding='utf-8') as f:
        tagdienst_data = json.load(f)
    
    print(f"   Last Updated: {tagdienst_data.get('last_updated', 'N/A')}")
    
    vormittag = tagdienst_data.get('tagdienst_vormittag', {})
    nachmittag = tagdienst_data.get('tagdienst_nachmittag', {})
    
    print("\n   Vormittag:")
    for team, ma_list in vormittag.items():
        print(f"     {team}: {len(ma_list)} Mitarbeiter")
        for ma in ma_list[:2]:
            print(f"       - {ma.get('anzeigename', '?')}")
    
    print("\n   Nachmittag:")
    for team, ma_list in nachmittag.items():
        print(f"     {team}: {len(ma_list)} Mitarbeiter")
        for ma in ma_list[:2]:
            print(f"       - {ma.get('anzeigename', '?')}")
    
    total_vorm = sum(len(v) for v in vormittag.values())
    total_nach = sum(len(v) for v in nachmittag.values())
    print(f"\n   TOTAL: Vormittag={total_vorm}, Nachmittag={total_nach}")
    
except FileNotFoundError:
    print("   ❌ Datei nicht gefunden")
except Exception as e:
    print(f"   ❌ Fehler: {e}")

# Lese alte teamplanung.json falls noch vorhanden
print("\n2. Alte teamplanung.json (falls vorhanden):")
try:
    with open('Json/teamplanung.json', 'r', encoding='utf-8') as f:
        old_data = json.load(f)
    
    print(f"   Last Updated: {old_data.get('last_updated', 'N/A')}")
    
    vormittag = old_data.get('tagdienst_vormittag', {})
    nachmittag = old_data.get('tagdienst_nachmittag', {})
    
    total_vorm = sum(len(v) for v in vormittag.values())
    total_nach = sum(len(v) for v in nachmittag.values())
    print(f"   TOTAL: Vormittag={total_vorm}, Nachmittag={total_nach}")
    
except FileNotFoundError:
    print("   ℹ️  Alte Datei existiert nicht mehr (normal nach Migration)")
except Exception as e:
    print(f"   ❌ Fehler: {e}")

print("\n" + "=" * 60)
print("ANLEITUNG:")
print("1. Öffne die App")
print("2. Gehe zu Tagdienst-Planung")
print("3. Weise einige Mitarbeiter zu (z.B. 2-3 Mitarbeiter ins Terminal)")
print("4. Klicke auf 'Tagdienst speichern'")
print("5. Führe diesen Test erneut aus")
print("=" * 60)
