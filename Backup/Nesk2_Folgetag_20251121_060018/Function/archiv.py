"""
Archiv-Funktion für erledigte und gelöschte Ereignisse
"""
from pathlib import Path
from datetime import datetime
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from Database.db_handler import DatabaseHandler


def execute_archiv() -> str:
    """
    Zeigt archivierte Ereignisse an
    
    Returns:
        Formatierter Text mit archivierten Ereignissen
    """
    try:
        db = DatabaseHandler()
        ereignisse = db.get_archiv_ereignisse()
        
        output = "═" * 80 + "\n"
        output += f"  ARCHIV - {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
        output += "═" * 80 + "\n\n"
        
        if ereignisse:
            output += f"Gefundene Einträge: {len(ereignisse)}\n\n"
            
            for e in ereignisse:
                status_text = "GELÖSCHT" if e['geloescht'] else e['status'].upper()
                erstellt = datetime.fromisoformat(e['erstellt_am']).strftime('%d.%m.%Y %H:%M')
                
                output += f"[{e['id']}] {e['titel']} - {status_text}\n"
                output += f"  Kategorie: {e['kategorie']} | Priorität: {e['prioritaet']}\n"
                output += f"  Erstellt: {erstellt}\n"
                
                if e.get('erledigt_am'):
                    erledigt = datetime.fromisoformat(e['erledigt_am']).strftime('%d.%m.%Y %H:%M')
                    output += f"  Erledigt: {erledigt}\n"
                
                if e.get('beschreibung'):
                    output += f"  Beschreibung: {e['beschreibung']}\n"
                
                if e.get('fahrzeug_kennzeichen'):
                    output += f"  Fahrzeug: {e['fahrzeug_kennzeichen']}\n"
                    
                if e.get('mitarbeiter_name') and e['mitarbeiter_name'] != ' ':
                    output += f"  Mitarbeiter: {e['mitarbeiter_name']}\n"
                
                output += "\n"
        else:
            output += "Keine archivierten Ereignisse gefunden.\n\n"
        
        output += "═" * 80 + "\n"
        
        return output
        
    except Exception as e:
        return f"Fehler beim Laden des Archivs:\n{str(e)}"


if __name__ == "__main__":
    print(execute_archiv())
