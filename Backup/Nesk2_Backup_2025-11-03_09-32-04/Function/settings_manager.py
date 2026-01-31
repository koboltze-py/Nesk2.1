"""
Einstellungs-Manager für Nesk2
Verwaltet Anwendungseinstellungen in JSON-Datei
"""
import json
from pathlib import Path
from typing import Any, Optional


class SettingsManager:
    """Verwaltet Anwendungseinstellungen"""
    
    DEFAULT_SETTINGS = {
        'dienstplan_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne',
        'sonderaufgaben_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Sonderaufgaben\Sonderaufgaben.xlsx',
        'aocc_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\AOCC\AOCC Lagebericht.xlsm',
        'drucksachen_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Drucksachen',
        'kyoscan_pfad': r'C:\KyoScan',
        'staerkemeldung_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\06_Stärkemeldung',
        'theme': 'System',
        'font_size': 11,
        'auto_refresh': True,
        'refresh_interval': 60  # Sekunden
    }
    
    def __init__(self, settings_file: Optional[str] = None):
        """
        Initialisiert Settings-Manager
        
        Args:
            settings_file: Pfad zur Einstellungsdatei (optional)
        """
        if settings_file is None:
            # Speichere in Json-Ordner
            self.settings_file = Path(__file__).parent.parent / "Json" / "settings.json"
        else:
            self.settings_file = Path(settings_file)
        
        # Stelle sicher dass Ordner existiert
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Lade oder erstelle Einstellungen
        self.settings = self._load_settings()
    
    def _load_settings(self) -> dict:
        """Lädt Einstellungen aus Datei oder erstellt Defaults"""
        if self.settings_file.exists():
            try:
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    # Merge mit Defaults (falls neue Settings hinzugefügt wurden)
                    settings = self.DEFAULT_SETTINGS.copy()
                    settings.update(loaded)
                    return settings
            except Exception as e:
                print(f"Warnung: Konnte Einstellungen nicht laden: {e}")
                return self.DEFAULT_SETTINGS.copy()
        else:
            # Erstelle neue Einstellungsdatei
            self._save_settings(self.DEFAULT_SETTINGS)
            return self.DEFAULT_SETTINGS.copy()
    
    def _save_settings(self, settings: dict):
        """Speichert Einstellungen in Datei"""
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Fehler beim Speichern der Einstellungen: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Gibt Einstellungswert zurück
        
        Args:
            key: Einstellungs-Schlüssel
            default: Standardwert falls Schlüssel nicht existiert
            
        Returns:
            Einstellungswert
        """
        return self.settings.get(key, default)
    
    def set(self, key: str, value: Any):
        """
        Setzt Einstellungswert und speichert
        
        Args:
            key: Einstellungs-Schlüssel
            value: Neuer Wert
        """
        self.settings[key] = value
        self._save_settings(self.settings)
    
    def get_all(self) -> dict:
        """Gibt alle Einstellungen zurück"""
        return self.settings.copy()
    
    def reset_to_defaults(self):
        """Setzt alle Einstellungen auf Standardwerte zurück"""
        self.settings = self.DEFAULT_SETTINGS.copy()
        self._save_settings(self.settings)
    
    def get_dienstplan_pfad(self) -> str:
        """Gibt Dienstplan-Pfad zurück"""
        return self.get('dienstplan_pfad', self.DEFAULT_SETTINGS['dienstplan_pfad'])
    
    def set_dienstplan_pfad(self, pfad: str):
        """Setzt Dienstplan-Pfad"""
        self.set('dienstplan_pfad', pfad)
    
    def get_sonderaufgaben_pfad(self) -> str:
        """Gibt Sonderaufgaben-Pfad zurück"""
        return self.get('sonderaufgaben_pfad', self.DEFAULT_SETTINGS['sonderaufgaben_pfad'])
    
    def set_sonderaufgaben_pfad(self, pfad: str):
        """Setzt Sonderaufgaben-Pfad"""
        self.set('sonderaufgaben_pfad', pfad)
    
    def get_drucksachen_pfad(self) -> str:
        """Gibt Drucksachen-Ordner zurück"""
        return self.get('drucksachen_pfad', self.DEFAULT_SETTINGS['drucksachen_pfad'])
    
    def set_drucksachen_pfad(self, pfad: str):
        """Setzt Drucksachen-Ordner"""
        self.set('drucksachen_pfad', pfad)
    
    def get_kyoscan_pfad(self) -> str:
        """Gibt KyoScan-Ordner zurück"""
        return self.get('kyoscan_pfad', self.DEFAULT_SETTINGS['kyoscan_pfad'])
    
    def set_kyoscan_pfad(self, pfad: str):
        """Setzt KyoScan-Ordner"""
        self.set('kyoscan_pfad', pfad)
    
    def get_staerkemeldung_pfad(self) -> str:
        """Gibt Stärkemeldung-Ordner zurück"""
        return self.get('staerkemeldung_pfad', self.DEFAULT_SETTINGS['staerkemeldung_pfad'])
    
    def set_staerkemeldung_pfad(self, pfad: str):
        """Setzt Stärkemeldung-Ordner"""
        self.set('staerkemeldung_pfad', pfad)
    
    def get_aocc_pfad(self) -> str:
        """Gibt AOCC-Datei-Pfad zurück"""
        return self.get('aocc_pfad', self.DEFAULT_SETTINGS['aocc_pfad'])
    
    def set_aocc_pfad(self, pfad: str):
        """Setzt AOCC-Datei-Pfad"""
        self.set('aocc_pfad', pfad)


if __name__ == "__main__":
    # Test
    settings = SettingsManager()
    
    print("=== Einstellungs-Test ===")
    print(f"Dienstplan-Pfad: {settings.get_dienstplan_pfad()}")
    print(f"Theme: {settings.get('theme')}")
    print(f"Alle Einstellungen: {settings.get_all()}")
    
    print("\n✓ Settings-Manager funktioniert!")
