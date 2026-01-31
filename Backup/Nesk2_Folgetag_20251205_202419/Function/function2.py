"""
Funktion 2: Beispiel-Funktion für Datenbankoperationen
"""
import sys
from pathlib import Path
from datetime import datetime

# Database-Modul importieren
sys.path.insert(0, str(Path(__file__).parent.parent))
from Database.db_handler import DatabaseHandler


def execute_function2():
    """
    Führt Funktion 2 aus: Datenbankoperationen
    
    Returns:
        str: Ergebnis der Funktion als formatierter Text
    """
    try:
        # Datenbankverbindung erstellen
        db = DatabaseHandler()
        
        result = f"Funktion 2 ausgeführt am {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n\n"
        result += "Datenbankoperationen:\n"
        
        # Beispiel: Daten in die Datenbank einfügen
        test_data = {
            'timestamp': datetime.now().isoformat(),
            'funktion': 'function2',
            'status': 'erfolgreich'
        }
        
        db.insert_data('logs', test_data)
        result += f"✓ Daten eingefügt: {test_data}\n\n"
        
        # Beispiel: Daten aus der Datenbank lesen
        all_logs = db.get_all_data('logs')
        result += f"Anzahl der Einträge in der Datenbank: {len(all_logs)}\n\n"
        
        if all_logs:
            result += "Letzte 5 Einträge:\n"
            for log in all_logs[-5:]:
                result += f"  - {log.get('timestamp', 'N/A')}: {log.get('funktion', 'N/A')} - {log.get('status', 'N/A')}\n"
        
        return result
        
    except Exception as e:
        return f"Fehler bei der Ausführung von Funktion 2: {str(e)}"


def validate_data(data):
    """
    Hilfs-Funktion zur Datenvalidierung
    
    Args:
        data: Zu validierende Daten
        
    Returns:
        bool: True wenn Daten valid sind
    """
    # Hier kann beliebige Validierungslogik implementiert werden
    if not data:
        return False
    return True


if __name__ == "__main__":
    # Test der Funktion
    print(execute_function2())
