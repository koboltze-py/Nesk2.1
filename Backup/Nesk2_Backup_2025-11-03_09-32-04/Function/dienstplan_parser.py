"""
Dienstplan-Parser für Excel-Dateien
Erkennt Namen, Dienstzeiten, Dispo/Betreuer-Unterscheidung
"""
import openpyxl
from pathlib import Path
from datetime import datetime, time
import re
import json
from typing import Dict, List, Tuple
from collections import Counter


class DienstplanParser:
    """Parser für Dienstplan-Excel-Dateien"""
    
    # Fallback-Werte falls JSON nicht geladen werden kann
    DEFAULT_BETREUER = ['T', 'T10', 'N', 'N10', 'NF', 'FB1', 'FB2', 'FB']
    DEFAULT_DISPO = ['DT', 'DT3', 'DN', 'DN3', 'D']
    DEFAULT_EXCLUDED = ['Lars Peters']
    
    def __init__(self, excel_path: str):
        """
        Initialisiert Parser
        
        Args:
            excel_path: Pfad zur Excel-Datei
        """
        self.excel_path = Path(excel_path)
        self.workbook = None
        self.sheet = None
        
        # Lade Konfiguration aus JSON
        self._load_config()
    
    def _load_config(self):
        """Lädt Dienst-Kategorien aus JSON-Konfiguration"""
        try:
            # Bestimme JSON-Pfad relativ zur Parser-Datei
            json_path = self.excel_path.parent.parent / 'Json' / 'dienstplan_config.json'
            
            # Wenn JSON nicht gefunden, suche im Workspace
            if not json_path.exists():
                # Gehe von Function-Ordner aus
                json_path = Path(__file__).parent.parent / 'Json' / 'dienstplan_config.json'
            
            if json_path.exists():
                with open(json_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # Lade Listen
                self.BETREUER_KATEGORIEN = config.get('betreuer_dienste', self.DEFAULT_BETREUER)
                self.DISPO_KATEGORIEN = config.get('dispo_dienste', self.DEFAULT_DISPO)
                self.EXCLUDED_NAMES = config.get('ausgeschlossene_namen', self.DEFAULT_EXCLUDED)
                self.EXPORT_CONFIG = config.get('export_dienste', {})
                
                print(f"✓ Dienst-Konfiguration geladen: {len(self.BETREUER_KATEGORIEN)} Betreuer, {len(self.DISPO_KATEGORIEN)} Dispo")
            else:
                # Fallback auf Standardwerte
                self.BETREUER_KATEGORIEN = self.DEFAULT_BETREUER
                self.DISPO_KATEGORIEN = self.DEFAULT_DISPO
                self.EXCLUDED_NAMES = self.DEFAULT_EXCLUDED
                self.EXPORT_CONFIG = {}
                print(f"⚠ JSON nicht gefunden, verwende Standardwerte: {json_path}")
                
        except Exception as e:
            # Bei Fehler: Fallback auf Standardwerte
            self.BETREUER_KATEGORIEN = self.DEFAULT_BETREUER
            self.DISPO_KATEGORIEN = self.DEFAULT_DISPO
            self.EXCLUDED_NAMES = self.DEFAULT_EXCLUDED
            self.EXPORT_CONFIG = {}
            print(f"⚠ Fehler beim Laden der Konfiguration: {e}")
    
    def soll_exportiert_werden(self, dienst_kategorie: str) -> bool:
        """
        Prüft ob ein Dienst im Word-Export erscheinen soll
        
        Args:
            dienst_kategorie: Dienst-Kürzel (z.B. 'T', 'NF', 'LG')
            
        Returns:
            True wenn Dienst exportiert werden soll, sonst False
        """
        if not self.EXPORT_CONFIG:
            # Fallback: Alle bekannten Dienste exportieren außer LG und ZBV
            return dienst_kategorie not in ['LG', 'ZBV']
        
        dienst_info = self.EXPORT_CONFIG.get(dienst_kategorie, {})
        return dienst_info.get('exportieren', True)
    
    def zeige_uhrzeit(self, dienst_kategorie: str) -> bool:
        """
        Prüft ob für einen Dienst die Uhrzeit angezeigt werden soll
        
        Args:
            dienst_kategorie: Dienst-Kürzel
            
        Returns:
            True wenn Uhrzeit angezeigt werden soll
        """
        if not self.EXPORT_CONFIG:
            return True  # Fallback: Immer Uhrzeit zeigen
        
        dienst_info = self.EXPORT_CONFIG.get(dienst_kategorie, {})
        return dienst_info.get('uhrzeit_anzeigen', True)
        
    def parse(self) -> dict:
        """
        Parst Excel-Datei und extrahiert Dienstplan-Daten
        
        Returns:
            dict mit keys: success, betreuer, dispo, kranke, error
        """
        try:
            # Excel laden
            self.workbook = openpyxl.load_workbook(self.excel_path, data_only=True)
            self.sheet = self.workbook.active
            
            # Daten sammeln
            betreuer_liste = []
            dispo_liste = []
            kranke_liste = []
            
            # Namen für Duplikatprüfung
            alle_nachnamen = []
            
            # Alle Zeilen durchgehen
            for row in self.sheet.iter_rows(min_row=1, values_only=False):
                person_data = self._parse_row(row)
                
                if person_data:
                    # Sammle Nachnamen für Duplikatcheck
                    alle_nachnamen.append(person_data['nachname'])
                    
                    # Nach Typ sortieren
                    if person_data['ist_krank']:
                        kranke_liste.append(person_data)
                    elif person_data['ist_dispo']:
                        dispo_liste.append(person_data)
                    else:
                        betreuer_liste.append(person_data)
            
            # Doppelte Nachnamen identifizieren
            nachname_counts = Counter(alle_nachnamen)
            doppelte_nachnamen = {name for name, count in nachname_counts.items() if count > 1}
            
            # Anzeigenamen generieren
            self._generate_display_names(betreuer_liste, doppelte_nachnamen)
            self._generate_display_names(dispo_liste, doppelte_nachnamen)
            self._generate_display_names(kranke_liste, doppelte_nachnamen)
            
            return {
                'success': True,
                'betreuer': betreuer_liste,
                'dispo': dispo_liste,
                'kranke': kranke_liste,
                'error': None
            }
            
        except Exception as e:
            return {
                'success': False,
                'betreuer': [],
                'dispo': [],
                'kranke': [],
                'error': str(e)
            }
        finally:
            if self.workbook:
                self.workbook.close()
    
    def _parse_row(self, row) -> dict:
        """
        Parst eine Zeile und extrahiert Personen-Daten
        
        Args:
            row: Excel-Zeile
            
        Returns:
            dict mit Personendaten oder None
        """
        # Excel-Format: Spalte D (Index 3) = Name, E (4) = Dienst, G (6) = Beginn, H (7) = Ende
        cells = [cell.value if hasattr(cell, 'value') else cell for cell in row]
        
        if len(cells) < 8:
            return None
        
        # Name in Spalte D (Index 3)
        name_cell = cells[3]
        if not name_cell or not isinstance(name_cell, str):
            return None
        
        # Parse Name (Format: "Nachname, Vorname")
        parsed_name = self._parse_name(name_cell)
        if not parsed_name:
            return None
        
        # Ausgeschlossene Namen filtern
        full_name = f"{parsed_name['vorname']} {parsed_name['nachname']}"
        if full_name in self.EXCLUDED_NAMES:
            return None
        
        # Dienst-Kategorie in Spalte E (Index 4)
        dienst_kategorie = None
        start_zeit = None
        end_zeit = None
        ist_krank = False
        
        dienst_cell = cells[4]
        if dienst_cell:
            dienst_text = str(dienst_cell).strip().upper()
            
            # Prüfe auf Krankmeldung
            if dienst_text in ['KRANK', 'K']:
                ist_krank = True
            elif dienst_text in self.BETREUER_KATEGORIEN or dienst_text in self.DISPO_KATEGORIEN:
                dienst_kategorie = dienst_text
        
        # Zeiten in Spalte G (Index 6) und H (Index 7)
        if not ist_krank:
            start_cell = cells[6] if len(cells) > 6 else None
            end_cell = cells[7] if len(cells) > 7 else None
            
            # Für ALLE Dispo (DT, DN, DT3, DN3): Zeiten auf volle Stunde abrunden
            round_times = dienst_kategorie in self.DISPO_KATEGORIEN
            
            if start_cell:
                start_zeit = self._parse_time(start_cell, round_to_hour=round_times)
            if end_cell:
                end_zeit = self._parse_time(end_cell, round_to_hour=round_times)
        
        # Person-Daten zusammenstellen
        return {
            'vorname': parsed_name['vorname'],
            'nachname': parsed_name['nachname'],
            'vollname': full_name,
            'anzeigename': parsed_name['nachname'],  # Wird später ggf. angepasst
            'dienst_kategorie': dienst_kategorie,
            'start_zeit': start_zeit,
            'end_zeit': end_zeit,
            'ist_dispo': dienst_kategorie in self.DISPO_KATEGORIEN if dienst_kategorie else False,
            'ist_krank': ist_krank
        }
    
    def _parse_name(self, name_text: str) -> dict:
        """
        Parst Namenstext und extrahiert Vor- und Nachname
        Format: "Nachname, Vorname" oder "Vorname Nachname"
        
        Args:
            name_text: Text mit Namen
            
        Returns:
            dict mit vorname, nachname oder None
        """
        # Bereinige Text
        name_text = name_text.strip()
        
        # Entferne Sonderzeichen aber behalte Umlaute, Bindestriche und Kommas
        name_text = re.sub(r'[^\w\säöüÄÖÜß\-,]', '', name_text)
        
        # Format: "Nachname, Vorname"
        if ',' in name_text:
            parts = name_text.split(',')
            if len(parts) == 2:
                nachname = parts[0].strip()
                vorname = parts[1].strip().split()[0]  # Nur erster Vorname
                return {
                    'vorname': vorname,
                    'nachname': nachname
                }
        
        # Format: "Vorname Nachname"
        parts = name_text.split()
        if len(parts) >= 2:
            vorname = parts[0]
            nachname = ' '.join(parts[1:])
            return {
                'vorname': vorname,
                'nachname': nachname
            }
        
        return None
    
    def _find_times_in_row(self, row, start_idx: int) -> Tuple[time, time]:
        """
        Sucht nach Zeitangaben in einer Zeile
        
        Args:
            row: Excel-Zeile
            start_idx: Start-Index für Suche
            
        Returns:
            Tuple (start_time, end_time) oder None
        """
        zeiten = []
        
        for cell in row[start_idx:]:
            if cell.value:
                # Prüfe ob es eine Zeit ist (datetime, time oder String)
                parsed_time = self._parse_time(cell.value)
                if parsed_time:
                    zeiten.append(parsed_time)
                    if len(zeiten) == 2:
                        break
        
        if len(zeiten) >= 2:
            return (zeiten[0], zeiten[1])
        
        return None
    
    def _parse_time(self, value, round_to_hour=False) -> time:
        """
        Parst Zeitwert aus verschiedenen Formaten
        
        Args:
            value: Zeit-Wert (datetime, time, string)
            round_to_hour: Auf volle Stunde abrunden (für DT3/DN3)
            
        Returns:
            time-Objekt oder None
        """
        try:
            # datetime-Objekt
            if isinstance(value, datetime):
                t = value.time()
                return self._round_to_hour(t) if round_to_hour else t
            
            # time-Objekt
            if isinstance(value, time):
                return self._round_to_hour(value) if round_to_hour else value
            
            # String parsen
            if isinstance(value, str):
                value = value.strip()
                
                # Format HH:MM oder H:MM
                match = re.match(r'(\d{1,2}):(\d{2})', value)
                if match:
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    parsed_time = time(hour, minute)
                    return self._round_to_hour(parsed_time) if round_to_hour else parsed_time
                
                # Format HHMM
                match = re.match(r'(\d{2})(\d{2})', value)
                if match:
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    parsed_time = time(hour, minute)
                    return self._round_to_hour(parsed_time) if round_to_hour else parsed_time
        
        except:
            pass
        
        return None
    
    def _round_to_hour(self, t: time) -> time:
        """
        Rundet Zeit auf volle Stunde AB (nicht auf, nur ab)
        
        Args:
            t: time-Objekt
            
        Returns:
            Gerundetes time-Objekt
        """
        # Immer ABrunden auf volle Stunde
        return time(t.hour, 0)
    
    def _generate_display_names(self, personen_liste: List[dict], doppelte_nachnamen: set):
        """
        Generiert Anzeigenamen (Nachname oder Nachname + Vorname-Initialen)
        
        Args:
            personen_liste: Liste von Person-Dicts
            doppelte_nachnamen: Set von Nachnamen die mehrfach vorkommen
        """
        for person in personen_liste:
            nachname = person['nachname']
            
            if nachname in doppelte_nachnamen:
                # Erste 2 Buchstaben des Vornamens + Nachname
                vorname_kurz = person['vorname'][:2].upper()
                person['anzeigename'] = f"{vorname_kurz}. {nachname}"
            else:
                # Nur Nachname
                person['anzeigename'] = nachname


def test_parser():
    """Testfunktion für Parser"""
    # Beispiel-Test
    parser = DienstplanParser(r"C:\Users\DRKairport\OneDrive - Deutsches Rotes Kreuz - Kreisverband Köln e.V\Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26\04_Tagesdienstpläne\test.xlsx")
    result = parser.parse()
    
    if result['success']:
        print("✅ Parsing erfolgreich!")
        print(f"\nBetreuer: {len(result['betreuer'])}")
        for b in result['betreuer']:
            print(f"  - {b['anzeigename']}: {b['dienst_kategorie']} ({b['start_zeit']}-{b['end_zeit']})")
        
        print(f"\nDispo: {len(result['dispo'])}")
        for d in result['dispo']:
            print(f"  - {d['anzeigename']}: {d['dienst_kategorie']} ({d['start_zeit']}-{d['end_zeit']})")
        
        print(f"\nKrankmeldungen: {len(result['kranke'])}")
        for k in result['kranke']:
            print(f"  - {k['anzeigename']}")
    else:
        print(f"❌ Fehler: {result['error']}")


if __name__ == "__main__":
    test_parser()
