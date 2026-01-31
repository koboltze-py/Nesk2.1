"""
Funktion 1: Beispiel-Funktion für Datenverarbeitung
"""
import json
from pathlib import Path
from datetime import datetime


def execute_function1():
    """
    Führt Funktion 1 aus: Liest Konfigurationsdaten und verarbeitet sie
    
    Returns:
        str: Ergebnis der Funktion als formatierter Text
    """
    try:
        # JSON-Datei laden
        json_path = Path(__file__).parent.parent / "Json" / "config.json"
        
        if json_path.exists():
            with open(json_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            result = f"Funktion 1 ausgeführt am {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n\n"
            result += "Geladene Konfiguration:\n"
            result += f"- Anwendungsname: {config.get('app_name', 'N/A')}\n"
            result += f"- Version: {config.get('version', 'N/A')}\n"
            result += f"- Organisation: {config.get('organisation', 'N/A')}\n"
            result += f"\nBeschreibung: {config.get('description', 'N/A')}\n"
            
            # Beispiel für Datenverarbeitung
            if 'settings' in config:
                result += "\nEinstellungen:\n"
                for key, value in config['settings'].items():
                    result += f"  - {key}: {value}\n"
                    
            return result
        else:
            return f"Fehler: Konfigurationsdatei nicht gefunden: {json_path}"
            
    except Exception as e:
        return f"Fehler bei der Ausführung von Funktion 1: {str(e)}"


def process_data(data):
    """
    Hilfs-Funktion zum Verarbeiten von Daten
    
    Args:
        data: Zu verarbeitende Daten
        
    Returns:
        Verarbeitete Daten
    """
    # Hier kann beliebige Datenverarbeitung implementiert werden
    return data


if __name__ == "__main__":
    # Test der Funktion
    print(execute_function1())
