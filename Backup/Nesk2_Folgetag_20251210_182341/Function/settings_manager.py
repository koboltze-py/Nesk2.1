"""
Einstellungs-Manager für Nesk2
Verwaltet Anwendungseinstellungen in JSON-Datei
Unterstützt Multi-User durch lokale user_settings.json
"""
import json
from pathlib import Path
from typing import Any, Optional
import os
import socket
import sys


class SettingsManager:
    """Verwaltet Anwendungseinstellungen mit Multi-User-Support"""
    
    DEFAULT_SETTINGS = {
        'dienstplan_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne',
        'sonderaufgaben_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Sonderaufgaben\Sonderaufgaben.xlsx',
        'aocc_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\AOCC\AOCC Lagebericht.xlsm',
        'drucksachen_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Drucksachen',
        'vordrucke_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Vordrucke',
        'unfallmeldebogen_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Unfallmeldebogen Vorlage',
        'kyoscan_pfad': r'C:\KyoScan',
        'staerkemeldung_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\06_Stärkemeldung',
        'code19_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\00_CODE 19\Code 19.xlsx',
        'drk_logo_pfad': r'C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\Nesk\Nesk2\Daten\Drk logo.png',
        'export_desktop_pfad': '',  # Leer = User Desktop verwenden
        'theme': 'System',
        'font_size': 11,
        'auto_refresh': True,
        'refresh_interval': 60,  # Sekunden
        'scroll_speed': 5,  # 1-10, höhere Werte = schnelleres Scrollen
        'export_exclusions': [],  # Liste von Mitarbeiter-IDs die vom Word-Export ausgeschlossen werden
        'view_mode_tagesuebersicht': 'tiles',  # 'tiles' oder 'list'
        'view_mode_mitarbeiter': 'tiles'  # 'tiles' oder 'list'
    }
    
    def __init__(self, settings_file: Optional[str] = None):
        """
        Initialisiert Settings-Manager
        
        Args:
            settings_file: Pfad zur Einstellungsdatei (optional)
        """
        # Globale Einstellungen (OneDrive-synchronisiert)
        if settings_file is None:
            # Bei gepackter EXE: Suche Json-Ordner
            if getattr(sys, 'frozen', False):
                # Gepackte EXE - nutze _MEIPASS für extrahierte Dateien
                base_path = Path(getattr(sys, '_MEIPASS', Path(sys.executable).parent))
                self.settings_file = base_path / "Json" / "settings.json"
            else:
                self.settings_file = Path(__file__).parent.parent / "Json" / "settings.json"
        else:
            self.settings_file = Path(settings_file)
        
        # Lokale User-Einstellungen (NICHT synchronisiert)
        self.user_settings_file = self._get_local_settings_path()
        
        # Hostname für Diagnose
        self.hostname = socket.gethostname()
        
        # Stelle sicher dass Ordner existieren
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        self.user_settings_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Lade Einstellungen (erst global, dann user-spezifisch überschreiben)
        self.settings = self._load_settings()
    
    def _get_local_settings_path(self) -> Path:
        """Gibt Pfad zu lokalen User-Einstellungen zurück (nicht synchronisiert)"""
        # AppData\Local\Nesk2 verwenden (wird NICHT von OneDrive synchronisiert)
        local_appdata = Path(os.getenv('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
        local_dir = local_appdata / 'Nesk2'
        return local_dir / 'user_settings.json'
    
    def _load_settings(self) -> dict:
        """Lädt Einstellungen: erst global, dann user-spezifisch"""
        # 1. Start mit Defaults
        settings = self.DEFAULT_SETTINGS.copy()
        
        # 2. Lade globale Einstellungen (OneDrive)
        if self.settings_file.exists():
            try:
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    global_settings = json.load(f)
                    settings.update(global_settings)
            except Exception as e:
                print(f"⚠ Konnte globale Einstellungen nicht laden: {e}")
        
        # 3. Lade user-lokale Einstellungen (überschreibt global)
        if self.user_settings_file.exists():
            try:
                with open(self.user_settings_file, 'r', encoding='utf-8') as f:
                    user_settings = json.load(f)
                    settings.update(user_settings)
                    print(f"✓ User-Einstellungen geladen für PC: {self.hostname}")
            except Exception as e:
                print(f"⚠ Konnte User-Einstellungen nicht laden: {e}")
        else:
            print(f"ℹ Keine User-Einstellungen gefunden, verwende Standardwerte")
        
        return settings
    
    def _save_settings(self, settings: dict, user_specific: bool = False):
        """
        Speichert Einstellungen
        
        Args:
            settings: Zu speichernde Einstellungen
            user_specific: True = nur lokal speichern, False = global speichern
        """
        try:
            if user_specific:
                # In lokaler User-Datei speichern (nicht synchronisiert)
                with open(self.user_settings_file, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, indent=4, ensure_ascii=False)
                print(f"✓ User-Einstellungen gespeichert für PC: {self.hostname}")
            else:
                # In globaler Datei speichern (OneDrive synchronisiert)
                with open(self.settings_file, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"❌ Fehler beim Speichern der Einstellungen: {e}")
    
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
    
    def set(self, key: str, value: Any, user_specific: bool = True):
        """
        Setzt Einstellungswert und speichert
        
        Args:
            key: Einstellungs-Schlüssel
            value: Neuer Wert
            user_specific: True = nur für diesen PC, False = für alle PCs
        """
        self.settings[key] = value
        
        if user_specific:
            # Lade aktuelle user_settings oder erstelle neue
            if self.user_settings_file.exists():
                try:
                    with open(self.user_settings_file, 'r', encoding='utf-8') as f:
                        user_settings = json.load(f)
                except:
                    user_settings = {}
            else:
                user_settings = {}
            
            # Aktualisiere nur den einen Key
            user_settings[key] = value
            self._save_settings(user_settings, user_specific=True)
        else:
            # In globalen Settings speichern
            self._save_settings(self.settings, user_specific=False)
    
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
    
    def get_code19_pfad(self) -> str:
        """Gibt CODE 19-Datei-Pfad zurück"""
        return self.get('code19_pfad', self.DEFAULT_SETTINGS.get('code19_pfad', ''))
    
    def set_code19_pfad(self, pfad: str):
        """Setzt CODE 19-Datei-Pfad"""
        self.set('code19_pfad', pfad)
    
    def get_drk_logo_pfad(self) -> str:
        """Gibt DRK-Logo-Pfad zurück"""
        return self.get('drk_logo_pfad', self.DEFAULT_SETTINGS.get('drk_logo_pfad', ''))
    
    def set_drk_logo_pfad(self, pfad: str):
        """Setzt DRK-Logo-Pfad"""
        self.set('drk_logo_pfad', pfad)
    
    def get_export_desktop_pfad(self) -> str:
        """Gibt Export-Desktop-Pfad zurück (leer = User Desktop)"""
        pfad = self.get('export_desktop_pfad', '')
        if not pfad:
            # Fallback auf User Desktop
            return str(Path.home() / "Desktop")
        return pfad
    
    def set_export_desktop_pfad(self, pfad: str):
        """Setzt Export-Desktop-Pfad"""
        self.set('export_desktop_pfad', pfad)
    
    def get_vordrucke_pfad(self) -> str:
        """Gibt Vordrucke-Ordner zurück"""
        return self.get('vordrucke_pfad', self.DEFAULT_SETTINGS.get('vordrucke_pfad', ''))
    
    def set_vordrucke_pfad(self, pfad: str):
        """Setzt Vordrucke-Ordner"""
        self.set('vordrucke_pfad', pfad)
    
    def get_unfallmeldebogen_pfad(self) -> str:
        """Gibt Unfallmeldebogen-Ordner zurück"""
        return self.get('unfallmeldebogen_pfad', self.DEFAULT_SETTINGS.get('unfallmeldebogen_pfad', ''))
    
    def set_unfallmeldebogen_pfad(self, pfad: str):
        """Setzt Unfallmeldebogen-Ordner"""
        self.set('unfallmeldebogen_pfad', pfad)
    
    def get_scroll_speed(self) -> int:
        """Gibt Scroll-Geschwindigkeit zurück (1-10)"""
        return self.get('scroll_speed', self.DEFAULT_SETTINGS.get('scroll_speed', 5))
    
    def set_scroll_speed(self, speed: int):
        """Setzt Scroll-Geschwindigkeit (1-10)"""
        if 1 <= speed <= 10:
            self.set('scroll_speed', speed)
    
    def get_export_exclusions(self) -> list:
        """Gibt Liste von Mitarbeiter-IDs zurück die vom Export ausgeschlossen sind"""
        return self.get('export_exclusions', self.DEFAULT_SETTINGS.get('export_exclusions', []))
    
    def set_export_exclusions(self, exclusions: list):
        """Setzt Export-Ausschluss-Liste"""
        self.set('export_exclusions', exclusions)
    
    def toggle_export_exclusion(self, mitarbeiter_id: str):
        """Toggle Export-Ausschluss für einen Mitarbeiter"""
        exclusions = self.get_export_exclusions()
        if mitarbeiter_id in exclusions:
            exclusions.remove(mitarbeiter_id)
        else:
            exclusions.append(mitarbeiter_id)
        self.set_export_exclusions(exclusions)
        return mitarbeiter_id in exclusions  # Return new state
    
    def get_view_mode_tagesuebersicht(self) -> str:
        """Gibt View-Mode für Tagesübersicht zurück ('tiles' oder 'list')"""
        return self.get('view_mode_tagesuebersicht', self.DEFAULT_SETTINGS.get('view_mode_tagesuebersicht', 'tiles'))
    
    def set_view_mode_tagesuebersicht(self, mode: str):
        """Setzt View-Mode für Tagesübersicht ('tiles' oder 'list')"""
        if mode in ['tiles', 'list']:
            self.set('view_mode_tagesuebersicht', mode)
    
    def get_view_mode_mitarbeiter(self) -> str:
        """Gibt View-Mode für Mitarbeiter zurück ('tiles' oder 'list')"""
        return self.get('view_mode_mitarbeiter', self.DEFAULT_SETTINGS.get('view_mode_mitarbeiter', 'tiles'))
    
    def set_view_mode_mitarbeiter(self, mode: str):
        """Setzt View-Mode für Mitarbeiter ('tiles' oder 'list')"""
        if mode in ['tiles', 'list']:
            self.set('view_mode_mitarbeiter', mode)



if __name__ == "__main__":
    # Test
    settings = SettingsManager()
    
    print("=== Einstellungs-Test ===")
    print(f"Dienstplan-Pfad: {settings.get_dienstplan_pfad()}")
    print(f"Theme: {settings.get('theme')}")
    print(f"Alle Einstellungen: {settings.get_all()}")
    
    print("\n✓ Settings-Manager funktioniert!")
