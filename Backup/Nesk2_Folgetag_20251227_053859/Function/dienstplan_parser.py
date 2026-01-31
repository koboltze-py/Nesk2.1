"""Dienstplan-Parser für Excel-Dateien
Erkennt Namen, Dienstzeiten, Dispo/Betreuer-Unterscheidung
"""
import openpyxl
from pathlib import Path
from datetime import datetime, time
import re
import sys
from typing import Dict, List, Tuple
from collections import Counter


class DienstplanParser:
    """Parser für Dienstplan-Excel-Dateien"""
    
    # Fallback-Werte falls Datenbank nicht geladen werden kann
    DEFAULT_BETREUER = ['T', 'T10', 'N', 'N10', 'NF', 'FB1', 'FB2', 'FB']
    DEFAULT_DISPO = ['DT', 'DT3', 'DN', 'DN3', 'D']
    DEFAULT_EXCLUDED = ['Lars Peters']
    
    def __init__(self, excel_path: str, db=None):
        """
        Initialisiert Parser
        
        Args:
            excel_path: Pfad zur Excel-Datei
            db: DatabaseHandler-Instanz (optional)
        """
        self.excel_path = Path(excel_path)
        self.workbook = None
        self.sheet = None
        self.column_map = None  # Wird in parse() ermittelt
        self.unbekannte_dienste = set()  # Sammelt unbekannte Dienst-Kürzel
        self.db = db
        
        # Lade Konfiguration aus Datenbank
        self._load_config()
    
    def _load_config(self):
        """Lädt Dienst-Kategorien aus Datenbank (oder Fallback)"""
        try:
            if self.db:
                # Lade aus Datenbank
                betreuer_kuerzel = self.db.get_diensttypen_by_typ('betreuer')
                dispo_kuerzel = self.db.get_diensttypen_by_typ('dispo')
                alle_diensttypen = self.db.get_all_diensttypen()
                
                self.BETREUER_KATEGORIEN = betreuer_kuerzel
                self.DISPO_KATEGORIEN = dispo_kuerzel
                self.EXCLUDED_NAMES = self.DEFAULT_EXCLUDED
                
                # Erstelle Export-Config aus Datenbank
                self.EXPORT_CONFIG = {}
                for dt in alle_diensttypen:
                    self.EXPORT_CONFIG[dt['kuerzel']] = {
                        'name': dt['name'],
                        'exportieren': dt['exportieren'],
                        'uhrzeit_anzeigen': dt['uhrzeit_anzeigen'],
                        'beschreibung': dt.get('beschreibung', '')
                    }
                
                print(f"✓ Dienst-Konfiguration aus Datenbank geladen: {len(self.BETREUER_KATEGORIEN)} Betreuer, {len(self.DISPO_KATEGORIEN)} Dispo")
            else:
                # Fallback auf Standardwerte
                self.BETREUER_KATEGORIEN = self.DEFAULT_BETREUER
                self.DISPO_KATEGORIEN = self.DEFAULT_DISPO
                self.EXCLUDED_NAMES = self.DEFAULT_EXCLUDED
                self.EXPORT_CONFIG = {}
                print(f"⚠ Keine Datenbank übergeben, verwende Standardwerte")
                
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
        # Leere oder None-Kategorien nicht exportieren
        if not dienst_kategorie:
            return False
            
        if not self.EXPORT_CONFIG:
            # Fallback: Alle bekannten Dienste exportieren außer LG und ZBV
            return dienst_kategorie not in ['LG', 'ZBV']
        
        dienst_info = self.EXPORT_CONFIG.get(dienst_kategorie)
        if dienst_info is None:
            # Unbekannte Dienste standardmäßig exportieren
            return True
        return dienst_info.get('exportieren', True)
    
    def zeige_uhrzeit(self, dienst_kategorie: str) -> bool:
        """
        Prüft ob für einen Dienst die Uhrzeit angezeigt werden soll
        
        Args:
            dienst_kategorie: Dienst-Kürzel
            
        Returns:
            True wenn Uhrzeit angezeigt werden soll
        """
        # Leere oder None-Kategorien: Keine Uhrzeit
        if not dienst_kategorie:
            return False
            
        if not self.EXPORT_CONFIG:
            return True  # Fallback: Immer Uhrzeit zeigen
        
        dienst_info = self.EXPORT_CONFIG.get(dienst_kategorie)
        if dienst_info is None:
            # Unbekannte Dienste: Uhrzeit zeigen
            return True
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
            
            # Spalten-Mapping ermitteln (dynamisch anhand Header)
            self.column_map = self._find_columns()
            if not self.column_map:
                return {
                    'success': False,
                    'betreuer': [],
                    'dispo': [],
                    'kranke': [],
                    'error': 'Konnte Header-Zeile nicht finden (benötigt: Name, Dienst, Beginn, Ende)'
                }
            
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
            
            # Warnung für unbekannte Dienste ausgeben
            if self.unbekannte_dienste:
                print(f"\n⚠️ WARNUNG: {len(self.unbekannte_dienste)} unbekannte Dienst-Typen gefunden:")
                for dienst in sorted(self.unbekannte_dienste):
                    print(f"   - '{dienst}'")
                print("   → Diese sollten in der Dienst-Konfiguration (Einstellungen) hinzugefügt werden\n")
            
            return {
                'success': True,
                'betreuer': betreuer_liste,
                'dispo': dispo_liste,
                'kranke': kranke_liste,
                'error': None,
                'unbekannte_dienste': list(self.unbekannte_dienste)  # Für UI-Anzeige
            }
            
        except Exception as e:
            import traceback
            print(f"\n❌ FEHLER beim Parsen:")
            print(f"   {type(e).__name__}: {e}")
            print(f"\nTraceback:")
            traceback.print_exc()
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
    
    def _find_columns(self) -> dict:
        """
        Findet die Header-Zeile und mappt Spalten-Namen zu Indizes
        
        Returns:
            dict mit keys: name, dienst, beginn, ende (Spalten-Indizes) oder None
        """
        # Suche Header-Zeile (erste Zeile mit 'Name' und 'Dienst')
        for row_idx in range(1, min(20, self.sheet.max_row + 1)):  # Max 20 Zeilen durchsuchen
            row = list(self.sheet[row_idx])
            row_values = [cell.value for cell in row]
            
            # Prüfe ob dies die Header-Zeile ist
            name_idx = None
            dienst_idx = None
            beginn_idx = None
            ende_idx = None
            
            for col_idx, value in enumerate(row_values):
                if value and isinstance(value, str):
                    value_upper = value.strip().upper()
                    if value_upper == 'NAME':
                        name_idx = col_idx
                    elif value_upper == 'DIENST':
                        dienst_idx = col_idx
                    elif value_upper == 'BEGINN':
                        beginn_idx = col_idx
                    elif value_upper == 'ENDE':
                        ende_idx = col_idx
            
            # Wenn Name und Dienst gefunden: Gültige Header-Zeile
            if name_idx is not None and dienst_idx is not None:
                print(f"✓ Header gefunden in Zeile {row_idx}: Name=Col {name_idx}, Dienst=Col {dienst_idx}, Beginn=Col {beginn_idx}, Ende=Col {ende_idx}")
                return {
                    'name': name_idx,
                    'dienst': dienst_idx,
                    'beginn': beginn_idx,
                    'ende': ende_idx,
                    'header_row': row_idx
                }
        
        return None
    
    def _parse_row(self, row) -> dict:
        """
        Parst eine Zeile und extrahiert Personen-Daten
        
        Args:
            row: Excel-Zeile
            
        Returns:
            dict mit Personendaten oder None
        """
        # Verwende dynamische Spalten-Indizes
        # Konvertiere row zu Liste für sicheren Zugriff
        row_list = list(row)
        cells = [cell.value if hasattr(cell, 'value') else cell for cell in row_list]
        
        # Prüfe ob genug Spalten vorhanden
        max_col_idx = max(self.column_map['name'], self.column_map['dienst'])
        if self.column_map['beginn'] is not None:
            max_col_idx = max(max_col_idx, self.column_map['beginn'])
        if self.column_map['ende'] is not None:
            max_col_idx = max(max_col_idx, self.column_map['ende'])
        
        # Prüfe ob Zeile genug Spalten hat und ob row_list lang genug ist
        if len(cells) <= max_col_idx or len(row_list) <= max_col_idx:
            return None
        
        # Name aus der dynamisch gefundenen Spalte
        name_cell_obj = row_list[self.column_map['name']]  # Das Cell-Objekt
        name_cell = cells[self.column_map['name']]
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
        
        # Prüfe Zellfarbe für Bulmorfahrer (gelb) und Zeilenfarbe (grau) - sowohl Name als auch Dienst-Spalte
        ist_bulmorfahrer = False
        zeilen_farbe = None  # Für Zebra-Streifen (FFF5F5F5)
        dienst_farbe = None  # Spezielle Dienst-Farbe (gelb, rot, blau, etc.)
        dienst_farbe_hex = None  # Original Hex-Code aus Excel
        
        cells_to_check = [name_cell_obj]
        
        # Füge auch die Dienst-Zelle hinzu, falls vorhanden
        dienst_cell_obj = row_list[self.column_map['dienst']]
        if dienst_cell_obj:
            cells_to_check.append(dienst_cell_obj)
        
        for cell_obj in cells_to_check:
            if hasattr(cell_obj, 'fill') and cell_obj.fill:
                try:
                    fill = cell_obj.fill
                    if fill.patternType in ['solid', 'solidFill']:
                        fgColor = fill.fgColor
                        if hasattr(fgColor, 'rgb') and fgColor.rgb:
                            color_hex = str(fgColor.rgb) if fgColor.rgb else ''
                            color_hex = color_hex.upper()
                            
                            # Speichere für Dienst-Zelle die Original-Farbe
                            if cell_obj == dienst_cell_obj and color_hex not in ['00000000', 'FFFFFFFF']:
                                dienst_farbe_hex = color_hex
                            
                            # Speichere Zeilenfarbe (Zebra-Streifen)
                            if color_hex == 'FFF5F5F5':
                                zeilen_farbe = 'gray'
                            
                            # Prüfe auf gelbe Farben (FFFFFF00, FFFF00, etc.)
                            if len(color_hex) >= 8:
                                # Format: AARRGGBB (mit Alpha)
                                rr_gg = color_hex[2:6]
                                bb = color_hex[6:8]
                                try:
                                    if rr_gg == 'FFFF' and int(bb, 16) <= 0x4F:
                                        ist_bulmorfahrer = True
                                        dienst_farbe = 'yellow'
                                        break
                                except ValueError:
                                    pass
                            elif len(color_hex) == 6:
                                # Format: RRGGBB (ohne Alpha)
                                rr_gg = color_hex[0:4]
                                bb = color_hex[4:6]
                                try:
                                    if rr_gg == 'FFFF' and int(bb, 16) <= 0x4F:
                                        ist_bulmorfahrer = True
                                        dienst_farbe = 'yellow'
                                        break
                                except ValueError:
                                    pass
                except Exception as e:
                    # Ignoriere Fehler beim Farb-Auslesen
                    pass
        
        # Dienst-Kategorie aus der dynamisch gefundenen Spalte
        dienst_kategorie = None
        start_zeit = None
        end_zeit = None
        ist_krank = False
        
        dienst_cell = cells[self.column_map['dienst']]
        if dienst_cell:
            dienst_text = str(dienst_cell).strip().upper()
            
            # Prüfe auf Krankmeldung
            if dienst_text in ['KRANK', 'K']:
                ist_krank = True
            elif dienst_text in self.BETREUER_KATEGORIEN or dienst_text in self.DISPO_KATEGORIEN:
                dienst_kategorie = dienst_text
            else:
                # Unbekannter Dienst - trotzdem verarbeiten aber warnen
                if dienst_text:  # Nur wenn nicht leer
                    dienst_kategorie = dienst_text
                    self.unbekannte_dienste.add(dienst_text)
                    print(f"⚠ Unbekannter Dienst '{dienst_text}' für {full_name} - wird trotzdem verarbeitet")
        
        # Zeiten aus den dynamisch gefundenen Spalten
        # Auch für kranke Mitarbeiter parsen, damit wir wissen welchen Dienst sie gehabt hätten
        # Für ALLE Dispo (DT, DN, DT3, DN3): Zeiten auf volle Stunde abrunden
        round_times = dienst_kategorie in self.DISPO_KATEGORIEN if dienst_kategorie else False
        
        if self.column_map['beginn'] is not None:
            start_cell = cells[self.column_map['beginn']]
            if start_cell:
                start_zeit = self._parse_time(start_cell, round_to_hour=round_times)
        
        if self.column_map['ende'] is not None:
            end_cell = cells[self.column_map['ende']]
            if end_cell:
                end_zeit = self._parse_time(end_cell, round_to_hour=round_times)
        
        # Ermittle Schichttyp basierend auf den Zeiten
        schicht_typ = self._ermittle_schichttyp(start_zeit, end_zeit)
        
        # Person-Daten zusammenstellen
        return {
            'vorname': parsed_name['vorname'],
            'nachname': parsed_name['nachname'],
            'vollname': full_name,
            'anzeigename': parsed_name['nachname'],  # Wird später ggf. angepasst
            'dienst_kategorie': dienst_kategorie,
            'start_zeit': start_zeit,
            'end_zeit': end_zeit,
            'schicht_typ': schicht_typ,  # NEU: 'tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtschicht_frueh', 'nachtschicht_spaet'
            'ist_dispo': dienst_kategorie in self.DISPO_KATEGORIEN if dienst_kategorie else False,
            'ist_krank': ist_krank,
            'ist_bulmorfahrer': ist_bulmorfahrer,  # Flag für gelbe Zellen
            'zeilen_farbe': zeilen_farbe,  # 'gray' für Zebra-Streifen, None für weiß
            'dienst_farbe': dienst_farbe,  # 'yellow' für Bulmorfahrer, 'red' für Krank
            'dienst_farbe_hex': dienst_farbe_hex  # Original Excel-Farbcode (z.B. FFFFFF00)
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
                vorname_teil = parts[1].strip()
                
                # Prüfe ob Vorname vorhanden ist
                if not vorname_teil:
                    return None  # Kein Vorname angegeben
                
                # Nur erster Vorname
                vorname_parts = vorname_teil.split()
                if not vorname_parts:
                    return None  # Vorname ist leer nach split
                    
                vorname = vorname_parts[0]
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
            row: Excel-Zeile (als Liste oder Tupel)
            start_idx: Start-Index für Suche
            
        Returns:
            Tuple (start_time, end_time) oder None
        """
        zeiten = []
        
        # Sicherstellen dass row eine Liste ist
        row_list = list(row) if not isinstance(row, list) else row
        
        for cell in row_list[start_idx:]:
            if hasattr(cell, 'value') and cell.value:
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
    
    def _ermittle_schichttyp(self, start_zeit, end_zeit):
        """
        Ermittelt den Schichttyp basierend auf Start- und Endzeit
        
        Logik:
        - Tagdienst Vormittag: Start zwischen 05:00-09:00, Ende zwischen 12:00-15:00
        - Tagdienst Nachmittag: Start zwischen 12:00-15:00, Ende zwischen 19:00-22:00
        - Nachtdienst Früh: Start zwischen 19:00-22:00, Ende zwischen 01:00-04:00
        - Nachtdienst Spät: Start zwischen 01:00-04:00, Ende zwischen 05:00-09:00
        
        Args:
            start_zeit: time-Objekt oder None
            end_zeit: time-Objekt oder None
            
        Returns:
            'tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtschicht_frueh', 
            'nachtschicht_spaet' oder None
        """
        if not start_zeit:
            return None
        
        start_hour = start_zeit.hour if isinstance(start_zeit, time) else start_zeit.hour
        
        # Tagdienst Vormittag (06:00-13:00)
        if 5 <= start_hour < 9:
            return 'tagdienst_vormittag'
        
        # Tagdienst Nachmittag (13:00-20:00)
        elif 12 <= start_hour < 15:
            return 'tagdienst_nachmittag'
        
        # Nachtdienst Früh (20:00-02:00)
        elif 19 <= start_hour < 23:
            return 'nachtschicht_frueh'
        
        # Nachtdienst Spät (02:00-06:00) - inkl. 00:00-05:00
        elif 0 <= start_hour < 5:
            return 'nachtschicht_spaet'
        
        # Default: Wenn unklar, verwende Startzeit
        # 09:00-12:00 -> Vormittag
        # 15:00-19:00 -> Nachmittag
        # 23:00-00:00 -> Früh
        elif 9 <= start_hour < 12:
            return 'tagdienst_vormittag'
        elif 15 <= start_hour < 19:
            return 'tagdienst_nachmittag'
        else:
            return 'nachtschicht_frueh'
    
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
            vorname = person['vorname']
            
            # Bei doppelten Nachnamen ODER Bindestrich im Nachnamen: 
            # Erste 2 Buchstaben des Vornamens anhängen (1. groß, 2. klein)
            if nachname in doppelte_nachnamen or '-' in nachname:
                if len(vorname) >= 2:
                    # Erster Buchstabe groß, zweiter klein
                    vorname_kurz = vorname[0].upper() + vorname[1].lower()
                    person['anzeigename'] = f"{nachname} {vorname_kurz}"
                elif len(vorname) == 1:
                    # Nur ein Buchstabe vorhanden
                    vorname_kurz = vorname[0].upper()
                    person['anzeigename'] = f"{nachname} {vorname_kurz}"
                else:
                    # Kein Vorname - nur Nachname
                    person['anzeigename'] = nachname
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
