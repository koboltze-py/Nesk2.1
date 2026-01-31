"""
Parser für Telefonnummern aus Excel-Datei
"""
import openpyxl
from pathlib import Path
from typing import Dict, List, Tuple


class TelefonnummernParser:
    """Parser für Telefonnummern-Excel-Datei"""
    
    # Firmenfarben für Airlines
    AIRLINE_COLORS = {
        'Eurowings / Lufthansa': {
            'bg': '#005999',  # Lufthansa Blau
            'hover': '#003d6b',
            'text': '#FFFFFF'
        },
        'Ryanair / Air Cairo': {
            'bg': '#073590',  # Ryanair Blau
            'hover': '#052668',
            'text': '#FFD300'
        },
        'Pegasus / Andere': {
            'bg': '#FFB81C',  # Pegasus Gelb
            'hover': '#e6a519',
            'text': '#000000'
        },
        'Turkish Airlines / Andere': {
            'bg': '#C70A0C',  # Turkish Airlines Rot
            'hover': '#9e0809',
            'text': '#FFFFFF'
        },
        'FKB Nummern': {
            'bg': '#2C5F2D',  # Dunkelgrün
            'hover': '#1f4420',
            'text': '#FFFFFF'
        },
        'Gates B': {
            'bg': '#1565C0',  # Blau
            'hover': '#0d47a1',
            'text': '#FFFFFF'
        },
        'Gates C': {
            'bg': '#00838F',  # Cyan
            'hover': '#006064',
            'text': '#FFFFFF'
        },
        'Gates D': {
            'bg': '#6A1B9A',  # Lila
            'hover': '#4A148C',
            'text': '#FFFFFF'
        },
        'Wichtige Nummern': {
            'bg': '#D32F2F',  # Rot
            'hover': '#B71C1C',
            'text': '#FFFFFF'
        }
    }
    
    def __init__(self, excel_path: str, wichtige_excel_path: str = None):
        """
        Initialisiert Parser
        
        Args:
            excel_path: Pfad zur Telefonnummern-Excel-Datei
            wichtige_excel_path: Pfad zur wichtige Tel nummern.xlsx
        """
        self.excel_path = Path(excel_path)
        self.wichtige_excel_path = Path(wichtige_excel_path) if wichtige_excel_path else None
        self.workbook = None
        
    def parse(self) -> dict:
        """
        Parst Excel-Datei und extrahiert Telefonnummern
        
        Returns:
            dict mit keys: success, checkin_groups, gate_groups, wichtige_group, error
        """
        try:
            self.workbook = openpyxl.load_workbook(self.excel_path, data_only=True)
            
            # Parse CIC Sheet (Check-In)
            checkin_groups = self._parse_cic_sheet()
            
            # Parse int Gate Sheet
            gate_groups = self._parse_gate_sheet()
            
            # Parse wichtige Nummern (optional)
            wichtige_group = None
            if self.wichtige_excel_path and self.wichtige_excel_path.exists():
                wichtige_group = self._parse_wichtige_nummern()
            
            return {
                'success': True,
                'checkin_groups': checkin_groups,
                'gate_groups': gate_groups,
                'wichtige_group': wichtige_group,
                'error': None
            }
            
        except Exception as e:
            return {
                'success': False,
                'checkin_groups': [],
                'gate_groups': [],
                'wichtige_group': None,
                'error': str(e)
            }
        finally:
            if self.workbook:
                self.workbook.close()
    
    def _parse_cic_sheet(self) -> List[Dict]:
        """Parst CIC Sheet für Check-In Nummern"""
        ws = self.workbook['CIC']
        groups = []
        
        # Check-In B: Eurowings (B 101-124) + Lufthansa (B 125-126)
        eurowings_numbers = []
        for row in range(6, 30):  # B 101 - B 124
            cic = ws.cell(row, 2).value  # Spalte B
            nummer = ws.cell(row, 3).value  # Spalte C
            if cic and nummer:
                eurowings_numbers.append({
                    'cic': str(cic).strip(),
                    'nummer': f"02203 40-{nummer}"
                })
        
        # Lufthansa B 125-126
        for row in range(30, 32):  # B 125 - B 126
            cic = ws.cell(row, 2).value
            nummer = ws.cell(row, 3).value
            if cic and nummer:
                eurowings_numbers.append({
                    'cic': str(cic).strip() + ' (Lufthansa)',
                    'nummer': f"02203 40-{nummer}"
                })
        
        groups.append({
            'name': 'Eurowings / Lufthansa',
            'color_config': self.AIRLINE_COLORS['Eurowings / Lufthansa'],
            'numbers': eurowings_numbers,
            'description': 'Check-In B (CIC 101-126)'
        })
        
        # Check-In C: Ryanair / Air Cairo (C 201-220)
        ryanair_numbers = []
        for row in range(6, 26):  # C 201 - C 220
            cic = ws.cell(row, 5).value  # Spalte E
            nummer = ws.cell(row, 6).value  # Spalte F
            if cic and nummer:
                ryanair_numbers.append({
                    'cic': str(cic).strip(),
                    'nummer': f"02203 40-{nummer}"
                })
        
        groups.append({
            'name': 'Ryanair / Air Cairo',
            'color_config': self.AIRLINE_COLORS['Ryanair / Air Cairo'],
            'numbers': ryanair_numbers,
            'description': 'Check-In C (CIC 201-220)'
        })
        
        # Check-In D 401-420: Pegasus / Andere (D 301-320)
        pegasus_numbers = []
        for row in range(6, 26):  # D 301 - D 320
            cic = ws.cell(row, 8).value  # Spalte H
            nummer = ws.cell(row, 9).value  # Spalte I
            if cic and nummer:
                pegasus_numbers.append({
                    'cic': str(cic).strip(),
                    'nummer': f"02203 40-{nummer}"
                })
        
        groups.append({
            'name': 'Pegasus / Andere',
            'color_config': self.AIRLINE_COLORS['Pegasus / Andere'],
            'numbers': pegasus_numbers,
            'description': 'Check-In D 401-420 (CIC 301-320)'
        })
        
        # Check-In D 421-440: Turkish Airlines / Andere (D 421-440)
        turkish_numbers = []
        for row in range(6, 26):  # D 421 - D 440
            cic = ws.cell(row, 11).value  # Spalte K
            nummer = ws.cell(row, 12).value  # Spalte L
            if cic and nummer:
                turkish_numbers.append({
                    'cic': str(cic).strip(),
                    'nummer': f"02203 40-{nummer}"
                })
        
        groups.append({
            'name': 'Turkish Airlines / Andere',
            'color_config': self.AIRLINE_COLORS['Turkish Airlines / Andere'],
            'numbers': turkish_numbers,
            'description': 'Check-In D 421-440 (CIC 421-440)'
        })
        
        return groups
    
    def _parse_gate_sheet(self) -> List[Dict]:
        """Parst int Gate Sheet"""
        ws = self.workbook['int Gate']
        groups = []
        
        # FKB Nummern (Spalte B-C, Zeilen 6-9 und 11-19)
        fkb_numbers = []
        
        # Erste Gruppe (Zeilen 6-9)
        for row in range(6, 10):
            name = ws.cell(row, 2).value  # Spalte B
            nummer = ws.cell(row, 3).value  # Spalte C
            if name and nummer:
                fkb_numbers.append({
                    'name': str(name).strip(),
                    'nummer': str(nummer).strip()
                })
        
        # Zweite Gruppe (Zeilen 11-19)
        for row in range(11, 20):
            name = ws.cell(row, 2).value  # Spalte B
            nummer = ws.cell(row, 3).value  # Spalte C
            if name and nummer:
                # Bei Nummern ohne Präfix: 02203 40- hinzufügen
                nummer_str = str(nummer).strip()
                if nummer_str.isdigit() and len(nummer_str) <= 4:
                    nummer_str = f"02203 40-{nummer_str}"
                fkb_numbers.append({
                    'name': str(name).strip(),
                    'nummer': nummer_str
                })
        
        groups.append({
            'name': 'FKB Nummern',
            'color_config': self.AIRLINE_COLORS['FKB Nummern'],
            'numbers': fkb_numbers,
            'description': 'Interne Flughafen-Nummern'
        })
        
        # Gates B (Spalte E-F)
        gates_b = []
        for row in range(6, 25):  # Mehr Zeilen durchsuchen
            gate = ws.cell(row, 5).value  # Spalte E
            nummer = ws.cell(row, 6).value  # Spalte F
            if gate and nummer:
                gates_b.append({
                    'gate': str(gate).strip(),
                    'nummer': f"02203 40-{nummer}"
                })
        
        if gates_b:
            groups.append({
                'name': 'Gates B',
                'color_config': self.AIRLINE_COLORS['Gates B'],
                'numbers': gates_b,
                'description': 'Gate-Telefone Terminal B'
            })
        
        # Gates C (Spalte H-I)
        gates_c = []
        for row in range(6, 25):
            gate = ws.cell(row, 8).value  # Spalte H
            nummer = ws.cell(row, 9).value  # Spalte I
            if gate and nummer:
                gates_c.append({
                    'gate': str(gate).strip(),
                    'nummer': f"02203 40-{nummer}"
                })
        
        if gates_c:
            groups.append({
                'name': 'Gates C',
                'color_config': self.AIRLINE_COLORS['Gates C'],
                'numbers': gates_c,
                'description': 'Gate-Telefone Terminal C'
            })
        
        # Gates D (Spalte K-L)
        gates_d = []
        for row in range(6, 25):
            gate = ws.cell(row, 11).value  # Spalte K
            nummer = ws.cell(row, 12).value  # Spalte L
            if gate and nummer:
                gates_d.append({
                    'gate': str(gate).strip(),
                    'nummer': f"02203 40-{nummer}"
                })
        
        if gates_d:
            groups.append({
                'name': 'Gates D',
                'color_config': self.AIRLINE_COLORS['Gates D'],
                'numbers': gates_d,
                'description': 'Gate-Telefone Terminal D'
            })
        
        return groups
    
    def _parse_wichtige_nummern(self) -> Dict:
        """Parst wichtige Tel nummern.xlsx"""
        try:
            wb = openpyxl.load_workbook(self.wichtige_excel_path, data_only=True)
            
            # Suche nach 'Telefonnummern ' Sheet (mit Leerzeichen!)
            ws = None
            for sheet_name in wb.sheetnames:
                if 'telefon' in sheet_name.lower():
                    ws = wb[sheet_name]
                    break
            
            if not ws:
                wb.close()
                return None
            
            numbers = []
            
            # Header in Zeile 2: Abt. | Name | Tel. | E-Mail
            # Daten ab Zeile 3
            for row in range(3, 30):  # Bis Zeile 30 (genug für alle Einträge)
                abt = ws.cell(row, 1).value  # Spalte A
                name = ws.cell(row, 2).value  # Spalte B
                tel = ws.cell(row, 3).value  # Spalte C
                email = ws.cell(row, 4).value  # Spalte D
                
                # Stoppe bei leeren Zeilen oder "Stand:" Zeile
                if not abt or (isinstance(abt, str) and 'stand' in abt.lower()):
                    break
                
                if name and tel:
                    entry = {
                        'abt': str(abt).strip() if abt else '',
                        'name': str(name).strip(),
                        'tel': str(tel).strip(),
                        'email': str(email).strip() if email else ''
                    }
                    numbers.append(entry)
            
            wb.close()
            
            return {
                'name': 'Wichtige Nummern',
                'color_config': self.AIRLINE_COLORS['Wichtige Nummern'],
                'numbers': numbers,
                'description': 'DRK & FKB Kontakte'
            }
            
        except Exception as e:
            print(f"Fehler beim Parsen wichtige Nummern: {e}")
            return None
