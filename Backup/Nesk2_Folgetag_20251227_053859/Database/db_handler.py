"""
Datenbank-Handler für Nesk2 mit SQLite
"""
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import os


class DatabaseHandler:
    """Handhabt alle Datenbankoperationen mit SQLite"""
    
    def __init__(self, db_file: Optional[str] = None):
        """
        Initialisiert den Datenbank-Handler
        
        Args:
            db_file: Pfad zur Datenbankdatei (optional)
        """
        if db_file is None:
            # Prüfe ob OneDrive-Pfad vorhanden ist (für Multi-PC Synchronisation)
            onedrive_base = os.environ.get('OneDrive', '')
            if onedrive_base:
                # Suche nach dem Nesk2-Ordner im OneDrive
                nesk_path = Path(onedrive_base)
                for part in ['Dateien von Erste-Hilfe-Station-Flughafen - DRK Köln e.V_ - !Gemeinsam.26', 'Nesk', 'Nesk2']:
                    found = False
                    for item in nesk_path.glob('*'):
                        if part in item.name:
                            nesk_path = item
                            found = True
                            break
                    if not found:
                        break
                
                # Wenn Nesk2-Ordner gefunden, nutze Database dort
                if nesk_path.name == 'Nesk2' or 'Nesk2' in str(nesk_path):
                    db_folder = nesk_path / 'Database'
                    if db_folder.exists():
                        self.db_file = db_folder / "nesk.db"
                    else:
                        # Fallback auf lokalen Pfad
                        self.db_file = Path(__file__).parent / "nesk.db"
                else:
                    self.db_file = Path(__file__).parent / "nesk.db"
            else:
                # Kein OneDrive - lokaler Pfad
                self.db_file = Path(__file__).parent / "nesk.db"
        else:
            self.db_file = Path(db_file)
            
        self._init_database()
        
    def _get_connection(self):
        """Erstellt eine neue Datenbankverbindung"""
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row  # Ermöglicht Zugriff per Spaltenname
        return conn
    
    def _init_database(self):
        """Erstellt alle benötigten Tabellen"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Tabelle: Fahrzeuge
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fahrzeuge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kennzeichen TEXT UNIQUE NOT NULL,
                typ TEXT NOT NULL,
                kategorie TEXT DEFAULT 'einsatz',
                status TEXT DEFAULT 'fahrbereit',
                letzte_wartung DATE,
                naechste_wartung DATE,
                notizen TEXT,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabelle: Fahrzeug-Status-Historie (für Tagesansicht)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fahrzeug_status_historie (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fahrzeug_id INTEGER NOT NULL,
                datum DATE NOT NULL,
                status TEXT NOT NULL,
                notiz TEXT,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (fahrzeug_id) REFERENCES fahrzeuge(id),
                UNIQUE(fahrzeug_id, datum)
            )
        """)
        
        # Tabelle: Fahrzeug-Historie (für Statusänderungen und Ereignisse)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fahrzeug_historie (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fahrzeug_id INTEGER NOT NULL,
                zeitstempel TIMESTAMP NOT NULL,
                ereignis TEXT NOT NULL,
                notiz TEXT,
                FOREIGN KEY (fahrzeug_id) REFERENCES fahrzeuge(id)
            )
        """)
        
        # Tabelle: Mitarbeiter
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mitarbeiter (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                vorname TEXT NOT NULL,
                position TEXT NOT NULL,
                kontakt TEXT,
                im_dienst INTEGER DEFAULT 0,
                dienst_start TIMESTAMP,
                dienst_ende TIMESTAMP,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabelle: Ereignisse
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ereignisse (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titel TEXT NOT NULL,
                beschreibung TEXT,
                kategorie TEXT NOT NULL,
                prioritaet TEXT DEFAULT 'normal',
                status TEXT DEFAULT 'offen',
                fahrzeug_id INTEGER,
                mitarbeiter_id INTEGER,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                erledigt_am TIMESTAMP,
                geloescht INTEGER DEFAULT 0,
                FOREIGN KEY (fahrzeug_id) REFERENCES fahrzeuge(id),
                FOREIGN KEY (mitarbeiter_id) REFERENCES mitarbeiter(id)
            )
        """)
        
        # Tabelle: Tagesberichte
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tagesberichte (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                datum DATE NOT NULL UNIQUE,
                bericht TEXT,
                wetter TEXT,
                besonderheiten TEXT,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabelle: Dienstpläne (importierte Excel-Dateien)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dienstplaene (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dateiname TEXT NOT NULL,
                datum DATE NOT NULL,
                import_datum TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                pfad TEXT,
                status TEXT DEFAULT 'aktiv'
            )
        """)
        
        # Tabelle: Dienstplan-Einträge (einzelne Personen im Dienstplan)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dienstplan_eintraege (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dienstplan_id INTEGER NOT NULL,
                mitarbeiter_id INTEGER,
                vorname TEXT NOT NULL,
                nachname TEXT NOT NULL,
                anzeigename TEXT NOT NULL,
                dienst_typ TEXT NOT NULL,
                dienst_kategorie TEXT,
                start_zeit TIME,
                end_zeit TIME,
                ist_dispo INTEGER DEFAULT 0,
                ist_krank INTEGER DEFAULT 0,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (dienstplan_id) REFERENCES dienstplaene(id),
                FOREIGN KEY (mitarbeiter_id) REFERENCES mitarbeiter(id)
            )
        """)
        
        # Tabelle: Telefonnummern
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS telefonnummern (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                gruppe TEXT NOT NULL,
                name TEXT,
                nummer TEXT NOT NULL,
                cic TEXT,
                gate TEXT,
                typ TEXT DEFAULT 'normal',
                sortierung INTEGER DEFAULT 0,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                aktualisiert_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabelle: Wichtige Telefonnummern
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS wichtige_telefonnummern (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                nummer TEXT NOT NULL,
                sortierung INTEGER DEFAULT 0,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                aktualisiert_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(name, nummer)
            )
        """)
        
        # Tabelle: Teamplanung (Tag/Nacht-Schichten mit Teamzuordnung)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS teamplanung (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                zeitfenster TEXT NOT NULL,
                team_id TEXT NOT NULL,
                anzeigename TEXT NOT NULL,
                dienst_kategorie TEXT,
                start_zeit TEXT,
                end_zeit TEXT,
                mitarbeiter_id TEXT,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                aktualisiert_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(zeitfenster, team_id, anzeigename)
            )
        """)
        
        # Tabelle: Teamplanungs-Snapshots (gespeicherte Planungen mit Datum und Toggle-Zuständen)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS teamplanung_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                dienstplan_datum DATE NOT NULL,
                excel_datei TEXT,
                beschreibung TEXT,
                tag_vorfeld_toggle INTEGER DEFAULT 0,
                tag_terminal_toggle INTEGER DEFAULT 0,
                tag_c72_toggle INTEGER DEFAULT 0,
                tag_bulmor_toggle INTEGER DEFAULT 0,
                tag_springer_toggle INTEGER DEFAULT 0,
                nacht_vorfeld_toggle INTEGER DEFAULT 0,
                nacht_terminal_toggle INTEGER DEFAULT 0,
                nacht_c72_toggle INTEGER DEFAULT 0,
                nacht_bulmor_toggle INTEGER DEFAULT 0,
                nacht_springer_toggle INTEGER DEFAULT 0,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(name, dienstplan_datum)
            )
        """)
        
        # Tabelle: Teamplanungs-Snapshot-Daten (Mitarbeiter-Zuordnungen pro Snapshot)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS teamplanung_snapshot_daten (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_id INTEGER NOT NULL,
                zeitfenster TEXT NOT NULL,
                team_id TEXT NOT NULL,
                anzeigename TEXT NOT NULL,
                dienst_kategorie TEXT,
                start_zeit TEXT,
                end_zeit TEXT,
                mitarbeiter_id TEXT,
                FOREIGN KEY (snapshot_id) REFERENCES teamplanung_snapshots(id) ON DELETE CASCADE
            )
        """)
        
        # Tabelle: E-Mobby Fahrer
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS emobby_fahrer (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nachname TEXT NOT NULL,
                vorname_initial TEXT,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                aktualisiert_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(nachname, vorname_initial)
            )
        """)
        
        # Tabelle: Diensttypen (ersetzt JSON-Konfiguration)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS diensttypen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kuerzel TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                typ TEXT NOT NULL CHECK(typ IN ('betreuer', 'dispo')),
                exportieren INTEGER DEFAULT 1,
                uhrzeit_anzeigen INTEGER DEFAULT 1,
                beschreibung TEXT,
                sortierung INTEGER DEFAULT 0,
                aktiv INTEGER DEFAULT 1,
                erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                aktualisiert_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
        
        # Schema-Upgrades: Teamteilung-Spalten hinzufügen (falls nicht vorhanden)
        self._upgrade_schema()
    
    def _upgrade_schema(self):
        """Erweitert das DB-Schema für neue Features (idempotent)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Prüfe ob Teamteilung-Spalten existieren
        cursor.execute("PRAGMA table_info(mitarbeiter)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'team_vorfeld' not in columns:
            cursor.execute("ALTER TABLE mitarbeiter ADD COLUMN team_vorfeld INTEGER DEFAULT 0")
        if 'team_terminal' not in columns:
            cursor.execute("ALTER TABLE mitarbeiter ADD COLUMN team_terminal INTEGER DEFAULT 0")
        if 'team_c72' not in columns:
            cursor.execute("ALTER TABLE mitarbeiter ADD COLUMN team_c72 INTEGER DEFAULT 0")
        if 'team_bulmor' not in columns:
            cursor.execute("ALTER TABLE mitarbeiter ADD COLUMN team_bulmor INTEGER DEFAULT 0")
        
        # Prüfe ob diensttypen Tabelle existiert
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='diensttypen'")
        if not cursor.fetchone():
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS diensttypen (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kuerzel TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    typ TEXT NOT NULL CHECK(typ IN ('betreuer', 'dispo')),
                    exportieren INTEGER DEFAULT 1,
                    uhrzeit_anzeigen INTEGER DEFAULT 1,
                    beschreibung TEXT,
                    sortierung INTEGER DEFAULT 0,
                    aktiv INTEGER DEFAULT 1,
                    erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    aktualisiert_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        
        conn.commit()
        conn.close()
    
    # ==================== FAHRZEUGE ====================
    
    def add_fahrzeug(self, kennzeichen: str, typ: str, **kwargs) -> int:
        """Fügt ein neues Fahrzeug hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO fahrzeuge (kennzeichen, typ, kategorie, status, letzte_wartung, naechste_wartung, notizen)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            kennzeichen,
            typ,
            kwargs.get('kategorie', 'einsatz'),
            kwargs.get('status', 'fahrbereit'),
            kwargs.get('letzte_wartung'),
            kwargs.get('naechste_wartung'),
            kwargs.get('notizen')
        ))
        
        fahrzeug_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return fahrzeug_id
    
    def get_all_fahrzeuge(self) -> List[Dict]:
        """Gibt alle Fahrzeuge zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fahrzeuge ORDER BY kategorie, kennzeichen")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_fahrzeuge_by_kategorie(self, kategorie: str) -> List[Dict]:
        """Gibt Fahrzeuge nach Kategorie zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fahrzeuge WHERE kategorie = ? ORDER BY kennzeichen", (kategorie,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def update_fahrzeug_status(self, fahrzeug_id: int, status: str):
        """Aktualisiert den Status eines Fahrzeugs"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE fahrzeuge SET status = ? WHERE id = ?", (status, fahrzeug_id))
        conn.commit()
        conn.close()
    
    def add_fahrzeug_historie(self, fahrzeug_id: int, ereignis: str, notiz: str = None):
        """Fügt einen Eintrag zur Fahrzeughistorie hinzu"""
        from datetime import datetime
        conn = self._get_connection()
        cursor = conn.cursor()
        
        zeitstempel = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            cursor.execute("""
                INSERT INTO fahrzeug_historie (fahrzeug_id, zeitstempel, ereignis, notiz)
                VALUES (?, ?, ?, ?)
            """, (fahrzeug_id, zeitstempel, ereignis, notiz))
            
            conn.commit()
            # Explizites Flush für Datei-Synchronisation
            import time
            time.sleep(0.1)
            print(f"[DEBUG] Fahrzeug-Historie gespeichert: ID={fahrzeug_id}, Ereignis={ereignis}")
        except Exception as e:
            print(f"[ERROR] Fehler beim Speichern der Fahrzeug-Historie: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def get_fahrzeug_letzter_zustand_info(self, fahrzeug_id: int):
        """Holt die letzte Notiz aus der Historie (für Zeitraum-Anzeige)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT notiz FROM fahrzeug_historie 
            WHERE fahrzeug_id = ? AND notiz IS NOT NULL
            ORDER BY zeitstempel DESC 
            LIMIT 1
        """, (fahrzeug_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row and row['notiz']:
            # Extrahiere nur die "Von: ... - Bis: ..." Zeile
            notiz = row['notiz']
            if 'Von:' in notiz and 'Bis:' in notiz:
                zeilen = notiz.split('\n')
                for zeile in zeilen:
                    if 'Von:' in zeile and 'Bis:' in zeile:
                        return zeile
        return None
    
    def update_fahrzeug(self, fahrzeug_id: int, **kwargs):
        """Aktualisiert Fahrzeugdaten"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        updates = []
        values = []
        
        for key in ['kennzeichen', 'typ', 'kategorie', 'status', 'letzte_wartung', 'naechste_wartung', 'notizen']:
            if key in kwargs:
                updates.append(f"{key} = ?")
                values.append(kwargs[key])
        
        if updates:
            values.append(fahrzeug_id)
            query = f"UPDATE fahrzeuge SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
    
    def delete_fahrzeug(self, fahrzeug_id: int):
        """Löscht ein Fahrzeug"""
        conn = self._get_connection()
        cursor = conn.cursor()
        # Erst Historie löschen
        cursor.execute("DELETE FROM fahrzeug_status_historie WHERE fahrzeug_id = ?", (fahrzeug_id,))
        # Dann Fahrzeug
        cursor.execute("DELETE FROM fahrzeuge WHERE id = ?", (fahrzeug_id,))
        conn.commit()
        conn.close()
    
    # ==================== FAHRZEUG-STATUS-HISTORIE ====================
    
    def set_fahrzeug_status_for_date(self, fahrzeug_id: int, datum: str, status: str, notiz: str = None):
        """Setzt Status für ein Fahrzeug an einem bestimmten Datum"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO fahrzeug_status_historie (fahrzeug_id, datum, status, notiz)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(fahrzeug_id, datum) DO UPDATE SET
                status = excluded.status,
                notiz = excluded.notiz,
                erstellt_am = CURRENT_TIMESTAMP
        """, (fahrzeug_id, datum, status, notiz))
        
        conn.commit()
        conn.close()
    
    def get_fahrzeug_status_for_date(self, fahrzeug_id: int, datum: str) -> Optional[Dict]:
        """Gibt Status eines Fahrzeugs für ein bestimmtes Datum zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Versuche exaktes Datum zu finden
        cursor.execute("""
            SELECT * FROM fahrzeug_status_historie 
            WHERE fahrzeug_id = ? AND datum = ?
        """, (fahrzeug_id, datum))
        
        row = cursor.fetchone()
        
        if not row:
            # Wenn kein Eintrag für heute, suche letzten bekannten Status (nicht in der Zukunft)
            cursor.execute("""
                SELECT * FROM fahrzeug_status_historie 
                WHERE fahrzeug_id = ? AND datum < ?
                ORDER BY datum DESC LIMIT 1
            """, (fahrzeug_id, datum))
            row = cursor.fetchone()
        
        conn.close()
        return dict(row) if row else None
    
    def get_fahrzeug_historie(self, fahrzeug_id: int, tage_zurueck: int = 30) -> List[Dict]:
        """Gibt Status-Historie eines Fahrzeugs zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        datum_von = datetime.now() - timedelta(days=tage_zurueck)
        
        cursor.execute("""
            SELECT id, fahrzeug_id, 
                   strftime('%Y-%m-%d', zeitstempel) as datum,
                   ereignis as status, 
                   notiz,
                   zeitstempel
            FROM fahrzeug_historie 
            WHERE fahrzeug_id = ? AND zeitstempel >= datetime(?)
            ORDER BY zeitstempel DESC
        """, (fahrzeug_id, datum_von.strftime('%Y-%m-%d %H:%M:%S')))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_alle_fahrzeug_status_for_date(self, datum: str) -> Dict[int, Dict]:
        """Gibt Status aller Fahrzeuge für ein Datum zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT f.id, f.kennzeichen, f.typ, f.kategorie, f.status as default_status,
                   h.status as datum_status, h.notiz, h.datum
            FROM fahrzeuge f
            LEFT JOIN fahrzeug_status_historie h ON f.id = h.fahrzeug_id AND h.datum = ?
            ORDER BY f.kategorie, f.kennzeichen
        """, (datum,))
        
        rows = cursor.fetchall()
        conn.close()
        
        result = {}
        for row in rows:
            row_dict = dict(row)
            fahrzeug_id = row_dict['id']
            
            # Wenn kein Status für das Datum, verwende letzten bekannten oder Default
            if not row_dict['datum_status']:
                # Suche letzten Status vor diesem Datum
                hist = self.get_fahrzeug_status_for_date(fahrzeug_id, datum)
                if hist:
                    row_dict['datum_status'] = hist['status']
                    row_dict['notiz'] = hist.get('notiz')
                else:
                    row_dict['datum_status'] = row_dict['default_status']
            
            result[fahrzeug_id] = row_dict
        
        return result
    
    # ==================== MITARBEITER ====================
    
    def add_mitarbeiter(self, name: str, vorname: str, position: str, **kwargs) -> int:
        """Fügt einen neuen Mitarbeiter hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO mitarbeiter (name, vorname, position, kontakt, im_dienst)
            VALUES (?, ?, ?, ?, ?)
        """, (name, vorname, position, kwargs.get('kontakt'), kwargs.get('im_dienst', 0)))
        
        mitarbeiter_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return mitarbeiter_id
    
    def get_all_mitarbeiter(self) -> List[Dict]:
        """Gibt alle Mitarbeiter zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM mitarbeiter ORDER BY name, vorname")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_mitarbeiter_im_dienst(self) -> List[Dict]:
        """Gibt alle Mitarbeiter im Dienst zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM mitarbeiter 
            WHERE im_dienst = 1 
            ORDER BY dienst_start DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def dienst_starten(self, mitarbeiter_id: int):
        """Startet einen Dienst für einen Mitarbeiter"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE mitarbeiter 
            SET im_dienst = 1, dienst_start = CURRENT_TIMESTAMP 
            WHERE id = ?
        """, (mitarbeiter_id,))
        conn.commit()
        conn.close()
    
    def dienst_beenden(self, mitarbeiter_id: int):
        """Beendet einen Dienst für einen Mitarbeiter"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE mitarbeiter 
            SET im_dienst = 0, dienst_ende = CURRENT_TIMESTAMP 
            WHERE id = ?
        """, (mitarbeiter_id,))
        conn.commit()
        conn.close()
    
    def get_mitarbeiter_by_id(self, mitarbeiter_id: int) -> Dict:
        """Gibt einen Mitarbeiter nach ID zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM mitarbeiter WHERE id = ?", (mitarbeiter_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    # ==================== TEAMTEILUNG ====================
    
    def update_mitarbeiter_team_status(self, mitarbeiter_id: int, team: str, status: int):
        """
        Aktualisiert den Team-Status eines Mitarbeiters
        team: 'vorfeld', 'terminal', 'c72' oder 'bulmor'
        status: 1 (aktiv) oder 0 (inaktiv)
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        column_map = {
            'vorfeld': 'team_vorfeld',
            'terminal': 'team_terminal',
            'c72': 'team_c72',
            'bulmor': 'team_bulmor'
        }
        column = column_map.get(team.lower())
        if column:
            cursor.execute(f"UPDATE mitarbeiter SET {column} = ? WHERE id = ?", (status, mitarbeiter_id))
            conn.commit()
        conn.close()
    
    def get_team_mitarbeiter(self, team: str) -> List[Dict]:
        """
        Gibt alle Mitarbeiter eines bestimmten Teams zurück (aus aktuellem Dienstplan)
        team: 'vorfeld', 'terminal', 'c72' oder 'bulmor'
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        column_map = {
            'vorfeld': 'team_vorfeld',
            'terminal': 'team_terminal',
            'c72': 'team_c72',
            'bulmor': 'team_bulmor'
        }
        column = column_map.get(team.lower())
        if column:
            # Hole Dienstplan-Einträge mit Team-Status aus Mitarbeiter-Tabelle
            cursor.execute(f"""
                SELECT de.*, m.{column} as team_status
                FROM dienstplan_eintraege de
                LEFT JOIN mitarbeiter m ON de.mitarbeiter_id = m.id
                WHERE m.{column} = 1
                ORDER BY de.anzeigename
            """)
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        conn.close()
        return []
    
    # ==================== EREIGNISSE ====================
    
    def add_ereignis(self, titel: str, kategorie: str, **kwargs) -> int:
        """Fügt ein neues Ereignis hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO ereignisse 
            (titel, beschreibung, kategorie, prioritaet, status, fahrzeug_id, mitarbeiter_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            titel,
            kwargs.get('beschreibung'),
            kategorie,
            kwargs.get('prioritaet', 'normal'),
            kwargs.get('status', 'offen'),
            kwargs.get('fahrzeug_id'),
            kwargs.get('mitarbeiter_id')
        ))
        
        ereignis_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return ereignis_id
    
    def get_ereignisse_zeitraum(self, tage_zurueck: int = 7) -> List[Dict]:
        """Gibt Ereignisse der letzten X Tage zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        datum_von = datetime.now() - timedelta(days=tage_zurueck)
        
        cursor.execute("""
            SELECT e.*, f.kennzeichen as fahrzeug_kennzeichen, 
                   m.name || ' ' || m.vorname as mitarbeiter_name
            FROM ereignisse e
            LEFT JOIN fahrzeuge f ON e.fahrzeug_id = f.id
            LEFT JOIN mitarbeiter m ON e.mitarbeiter_id = m.id
            WHERE e.geloescht = 0 AND e.erstellt_am >= ?
            ORDER BY e.erstellt_am DESC
        """, (datum_von,))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_offene_ereignisse(self) -> List[Dict]:
        """
        Gibt alle offenen Ereignisse zurück
        Zeitfilter: 7 Tage zurück bis 4 Wochen voraus
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT e.*, f.kennzeichen as fahrzeug_kennzeichen,
                   m.name || ' ' || m.vorname as mitarbeiter_name
            FROM ereignisse e
            LEFT JOIN fahrzeuge f ON e.fahrzeug_id = f.id
            LEFT JOIN mitarbeiter m ON e.mitarbeiter_id = m.id
            WHERE e.status = 'offen' 
                AND e.geloescht = 0
                AND e.erstellt_am >= datetime('now', '-7 days')
                AND e.erstellt_am <= datetime('now', '+28 days')
            ORDER BY 
                CASE e.prioritaet 
                    WHEN 'hoch' THEN 1 
                    WHEN 'normal' THEN 2 
                    WHEN 'niedrig' THEN 3 
                END,
                e.erstellt_am DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def ereignis_als_erledigt_markieren(self, ereignis_id: int):
        """Markiert ein Ereignis als erledigt"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE ereignisse 
            SET status = 'erledigt', erledigt_am = CURRENT_TIMESTAMP, erledigt = 1
            WHERE id = ?
        """, (ereignis_id,))
        conn.commit()
        conn.close()
    
    def ereignis_wiederoeffnen(self, ereignis_id: int):
        """Öffnet ein erledigtes Ereignis wieder"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE ereignisse 
            SET status = 'offen', erledigt_am = NULL, erledigt = 0
            WHERE id = ?
        """, (ereignis_id,))
        conn.commit()
        conn.close()
    
    def ereignis_loeschen(self, ereignis_id: int):
        """Löscht ein Ereignis (soft delete)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE ereignisse SET geloescht = 1 WHERE id = ?", (ereignis_id,))
        conn.commit()
        conn.close()
    
    def clean_alte_ereignisse(self):
        """
        Löscht automatisch:
        - Erledigte Ereignisse älter als 14 Tage
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Erledigte Ereignisse älter als 14 Tage löschen
        cursor.execute("""
            UPDATE ereignisse 
            SET geloescht = 1
            WHERE status = 'erledigt' 
                AND erledigt_am IS NOT NULL
                AND erledigt_am < datetime('now', '-14 days')
                AND geloescht = 0
        """)
        
        geloescht_count = cursor.rowcount
        conn.commit()
        conn.close()
        
        return geloescht_count
    
    def get_geloeschte_ereignisse(self) -> List[Dict]:
        """Gibt gelöschte Ereignisse zurück (Papierkorb)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT e.*, f.kennzeichen as fahrzeug_kennzeichen,
                   m.name || ' ' || m.vorname as mitarbeiter_name
            FROM ereignisse e
            LEFT JOIN fahrzeuge f ON e.fahrzeug_id = f.id
            LEFT JOIN mitarbeiter m ON e.mitarbeiter_id = m.id
            WHERE e.geloescht = 1
            ORDER BY e.erstellt_am DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        
        ereignisse = []
        for row in rows:
            ereignisse.append({
                'id': row[0],
                'titel': row[1],
                'beschreibung': row[2],
                'kategorie': row[3],
                'prioritaet': row[4],
                'status': row[5],
                'fahrzeug_id': row[6],
                'mitarbeiter_id': row[7],
                'erstellt_am': row[8],
                'erledigt_am': row[9],
                'geloescht': row[10],
                'fahrzeug_kennzeichen': row[11],
                'mitarbeiter_name': row[12]
            })
        
        return ereignisse
    
    def ereignis_wiederherstellen(self, ereignis_id: int):
        """Stellt ein gelöschtes Ereignis wieder her"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE ereignisse SET geloescht = 0 WHERE id = ?", (ereignis_id,))
        conn.commit()
        conn.close()
    
    def get_archiv_ereignisse(self) -> List[Dict]:
        """Gibt archivierte/gelöschte Ereignisse zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT e.*, f.kennzeichen as fahrzeug_kennzeichen,
                   m.name || ' ' || m.vorname as mitarbeiter_name
            FROM ereignisse e
            LEFT JOIN fahrzeuge f ON e.fahrzeug_id = f.id
            LEFT JOIN mitarbeiter m ON e.mitarbeiter_id = m.id
            WHERE e.geloescht = 1 OR e.status = 'archiviert'
            ORDER BY e.erstellt_am DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    # ==================== TAGESBERICHTE ====================
    
    def save_tagesbericht(self, datum: str, bericht: str, **kwargs):
        """Speichert oder aktualisiert einen Tagesbericht"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO tagesberichte (datum, bericht, wetter, besonderheiten)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(datum) DO UPDATE SET
                bericht = excluded.bericht,
                wetter = excluded.wetter,
                besonderheiten = excluded.besonderheiten
        """, (datum, bericht, kwargs.get('wetter'), kwargs.get('besonderheiten')))
        
        conn.commit()
        conn.close()
    
    def get_tagesbericht(self, datum: str) -> Optional[Dict]:
        """Gibt den Tagesbericht für ein bestimmtes Datum zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tagesberichte WHERE datum = ?", (datum,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_tagesberichte_zeitraum(self, tage_zurueck: int = 7) -> List[Dict]:
        """Gibt Tagesberichte der letzten X Tage zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        datum_von = datetime.now() - timedelta(days=tage_zurueck)
        
        cursor.execute("""
            SELECT * FROM tagesberichte 
            WHERE datum >= date(?)
            ORDER BY datum DESC
        """, (datum_von.strftime('%Y-%m-%d'),))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    # ==================== DIENSTPLÄNE ====================
    
    def add_dienstplan(self, dateiname: str, datum: str, pfad: str) -> int:
        """Fügt einen neuen Dienstplan hinzu"""
        import os
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Hole modification time der Datei
        datei_mtime = None
        if pfad and os.path.exists(pfad):
            datei_mtime = os.path.getmtime(pfad)
        
        cursor.execute("""
            INSERT INTO dienstplaene (dateiname, datum, pfad, datei_mtime)
            VALUES (?, ?, ?, ?)
        """, (dateiname, datum, pfad, datei_mtime))
        
        dienstplan_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return dienstplan_id
    
    def add_dienstplan_eintrag(self, dienstplan_id: int, person_data: dict) -> int:
        """Fügt einen Dienstplan-Eintrag hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Versuche Mitarbeiter zu finden
        mitarbeiter_id = None
        cursor.execute("""
            SELECT id FROM mitarbeiter 
            WHERE name = ? AND vorname = ?
        """, (person_data['nachname'], person_data['vorname']))
        
        row = cursor.fetchone()
        if row:
            mitarbeiter_id = row['id']
        
        # Dienst-Typ bestimmen
        dienst_typ = 'dispo' if person_data['ist_dispo'] else 'betreuer'
        if person_data['ist_krank']:
            dienst_typ = 'krank'
        
        # Zeit-Objekte in Strings konvertieren für SQLite
        start_zeit_str = None
        end_zeit_str = None
        
        if person_data.get('start_zeit'):
            start_zeit_str = person_data['start_zeit'].strftime('%H:%M:%S')
        if person_data.get('end_zeit'):
            end_zeit_str = person_data['end_zeit'].strftime('%H:%M:%S')
        
        cursor.execute("""
            INSERT INTO dienstplan_eintraege (
                dienstplan_id, mitarbeiter_id, vorname, nachname, anzeigename,
                dienst_typ, dienst_kategorie, start_zeit, end_zeit,
                ist_dispo, ist_krank
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dienstplan_id,
            mitarbeiter_id,
            person_data['vorname'],
            person_data['nachname'],
            person_data['anzeigename'],
            dienst_typ,
            person_data.get('dienst_kategorie'),
            start_zeit_str,
            end_zeit_str,
            1 if person_data['ist_dispo'] else 0,
            1 if person_data['ist_krank'] else 0
        ))
        
        eintrag_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return eintrag_id
    
    def get_dienstplan(self, dienstplan_id: int) -> Optional[Dict]:
        """Gibt einen Dienstplan zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM dienstplaene WHERE id = ?", (dienstplan_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_all_dienstplaene(self) -> List[Dict]:
        """Gibt alle Dienstpläne zurück, sortiert nach Datum (neueste zuerst)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT d.*, COUNT(de.id) as anzahl_eintraege
            FROM dienstplaene d
            LEFT JOIN dienstplan_eintraege de ON d.id = de.dienstplan_id
            GROUP BY d.id
            ORDER BY d.datum DESC, d.id DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_dienstplan_eintraege(self, dienstplan_id: int) -> List[Dict]:
        """Gibt alle Einträge eines Dienstplans zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM dienstplan_eintraege 
            WHERE dienstplan_id = ?
            ORDER BY ist_dispo, nachname
        """, (dienstplan_id,))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def delete_dienstplan_by_datum(self, datum: str) -> int:
        """Löscht alle Dienstpläne für ein bestimmtes Datum"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Erst IDs der zu löschenden Dienstpläne ermitteln
        cursor.execute("SELECT id FROM dienstplaene WHERE datum = ?", (datum,))
        dienstplan_ids = [row['id'] for row in cursor.fetchall()]
        
        if not dienstplan_ids:
            conn.close()
            return 0
        
        # Einträge löschen
        placeholders = ','.join('?' * len(dienstplan_ids))
        cursor.execute(f"DELETE FROM dienstplan_eintraege WHERE dienstplan_id IN ({placeholders})", dienstplan_ids)
        
        # Dienstpläne löschen
        cursor.execute("DELETE FROM dienstplaene WHERE datum = ?", (datum,))
        
        geloescht = cursor.rowcount
        conn.commit()
        conn.close()
        return geloescht
    
    def delete_dienstplan_eintraege(self, dienstplan_id: int) -> int:
        """
        Löscht alle Einträge eines Dienstplans (für Neu-Import)
        
        Args:
            dienstplan_id: ID des Dienstplans
            
        Returns:
            Anzahl der gelöschten Einträge
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM dienstplan_eintraege WHERE dienstplan_id = ?", (dienstplan_id,))
        
        geloescht = cursor.rowcount
        conn.commit()
        conn.close()
        return geloescht
    
    def get_aktuelle_dienstplaene(self, tage: int = 7) -> List[Dict]:
        """Gibt Dienstpläne der letzten X Tage zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        datum_von = datetime.now() - timedelta(days=tage)
        
        cursor.execute("""
            SELECT * FROM dienstplaene 
            WHERE datum >= date(?) AND status = 'aktiv'
            ORDER BY datum DESC
        """, (datum_von.strftime('%Y-%m-%d'),))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def check_dienstplan_datei_geaendert(self, dienstplan_id: int) -> bool:
        """
        Prüft, ob sich die Dienstplan-Datei seit dem Import geändert hat
        
        Args:
            dienstplan_id: ID des Dienstplans
            
        Returns:
            True wenn Datei geändert wurde, False sonst
        """
        import os
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT pfad, datei_mtime FROM dienstplaene 
            WHERE id = ?
        """, (dienstplan_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return False
        
        pfad = row['pfad']
        gespeicherte_mtime = row['datei_mtime']
        
        # Keine Datei oder kein Pfad = keine Änderung
        if not pfad or not os.path.exists(pfad):
            return False
        
        # Prüfe aktuelle mtime
        aktuelle_mtime = os.path.getmtime(pfad)
        
        # Wenn keine gespeicherte mtime, dann geändert
        if gespeicherte_mtime is None:
            return True
        
        # Vergleiche (mit kleiner Toleranz für Rundungsfehler)
        return abs(aktuelle_mtime - gespeicherte_mtime) > 1.0
    
    def update_dienstplan_mtime(self, dienstplan_id: int) -> bool:
        """
        Aktualisiert die gespeicherte modification time eines Dienstplans
        
        Args:
            dienstplan_id: ID des Dienstplans
            
        Returns:
            True bei Erfolg, False sonst
        """
        import os
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT pfad FROM dienstplaene WHERE id = ?", (dienstplan_id,))
        row = cursor.fetchone()
        
        if not row or not row['pfad']:
            conn.close()
            return False
        
        pfad = row['pfad']
        if not os.path.exists(pfad):
            conn.close()
            return False
        
        neue_mtime = os.path.getmtime(pfad)
        cursor.execute("""
            UPDATE dienstplaene 
            SET datei_mtime = ? 
            WHERE id = ?
        """, (neue_mtime, dienstplan_id))
        
        conn.commit()
        conn.close()
        return True

    # ==================== SCAN-KACHELN ====================
    
    def get_all_scan_kacheln(self):
        """Gibt alle Scan-Kacheln zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, typ, email_adresse, cc, anhang_ordner, standard_text, erstellt_am
            FROM scan_kacheln
            ORDER BY erstellt_am DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def add_scan_kachel(self, name, typ, email_adresse=None, cc=None, anhang_ordner=None, standard_text=None):
        """Fügt neue Scan-Kachel hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO scan_kacheln (name, typ, email_adresse, cc, anhang_ordner, standard_text)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, typ, email_adresse, cc, anhang_ordner, standard_text))
        conn.commit()
        kachel_id = cursor.lastrowid
        conn.close()
        return kachel_id
    
    def delete_scan_kachel(self, kachel_id):
        """Löscht eine Scan-Kachel"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM scan_kacheln WHERE id = ?", (kachel_id,))
        conn.commit()
        conn.close()
    
    # ==================== TELEFONNUMMERN ====================
    
    def get_all_telefonnummern_grouped(self) -> List[Dict]:
        """Gibt alle Telefonnummern gruppiert zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT gruppe, name, nummer, cic, gate, typ, sortierung
            FROM telefonnummern
            ORDER BY gruppe, sortierung, name
        """)
        rows = cursor.fetchall()
        conn.close()
        
        # Gruppiere nach Gruppe
        grouped = {}
        for row in rows:
            row_dict = dict(row)
            gruppe = row_dict['gruppe']
            if gruppe not in grouped:
                grouped[gruppe] = []
            grouped[gruppe].append(row_dict)
        
        return grouped
    
    def add_telefonnummer(self, gruppe: str, name: str, nummer: str, cic: str = None, gate: str = None, typ: str = 'normal') -> int:
        """Fügt eine neue Telefonnummer hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Hole höchste Sortierung in der Gruppe
        cursor.execute("SELECT MAX(sortierung) FROM telefonnummern WHERE gruppe = ?", (gruppe,))
        max_sort = cursor.fetchone()[0]
        sortierung = (max_sort or 0) + 1
        
        cursor.execute("""
            INSERT INTO telefonnummern (gruppe, name, nummer, cic, gate, typ, sortierung)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (gruppe, name, nummer, cic, gate, typ, sortierung))
        
        tel_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return tel_id
    
    def update_telefonnummer(self, tel_id: int, **kwargs):
        """Aktualisiert eine Telefonnummer"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        updates = []
        values = []
        
        for key in ['gruppe', 'name', 'nummer', 'cic', 'gate', 'typ', 'sortierung']:
            if key in kwargs:
                updates.append(f"{key} = ?")
                values.append(kwargs[key])
        
        if updates:
            updates.append("aktualisiert_am = CURRENT_TIMESTAMP")
            values.append(tel_id)
            
            query = f"UPDATE telefonnummern SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
    
    def update_telefonnummer_by_name_nummer(self, old_name: str, old_nummer: str, new_name: str, new_nummer: str):
        """Aktualisiert eine Telefonnummer anhand von Name und Nummer"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE telefonnummern 
            SET name = ?, nummer = ?, aktualisiert_am = CURRENT_TIMESTAMP
            WHERE name = ? AND nummer = ?
        """, (new_name, new_nummer, old_name, old_nummer))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    def delete_telefonnummer(self, tel_id: int):
        """Löscht eine Telefonnummer"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM telefonnummern WHERE id = ?", (tel_id,))
        conn.commit()
        conn.close()
    
    def delete_telefonnummer_by_name_nummer(self, name: str, nummer: str):
        """Löscht eine Telefonnummer anhand von Name und Nummer"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM telefonnummern WHERE name = ? AND nummer = ?", (name, nummer))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    # ==================== WICHTIGE TELEFONNUMMERN ====================
    
    def get_all_wichtige_telefonnummern(self) -> List[Dict]:
        """Gibt alle wichtigen Telefonnummern zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, nummer, sortierung
            FROM wichtige_telefonnummern
            ORDER BY sortierung, name
        """)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def add_wichtige_telefonnummer(self, name: str, nummer: str) -> int:
        """Fügt eine wichtige Telefonnummer hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Hole höchste Sortierung
        cursor.execute("SELECT MAX(sortierung) FROM wichtige_telefonnummern")
        max_sort = cursor.fetchone()[0]
        sortierung = (max_sort or 0) + 1
        
        try:
            cursor.execute("""
                INSERT INTO wichtige_telefonnummern (name, nummer, sortierung)
                VALUES (?, ?, ?)
            """, (name, nummer, sortierung))
            tel_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return tel_id
        except sqlite3.IntegrityError:
            # Duplikat existiert bereits
            conn.close()
            return None
    
    def update_wichtige_telefonnummer(self, tel_id: int, name: str, nummer: str):
        """Aktualisiert eine wichtige Telefonnummer"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE wichtige_telefonnummern
            SET name = ?, nummer = ?, aktualisiert_am = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (name, nummer, tel_id))
        conn.commit()
        conn.close()
    
    def update_wichtige_telefonnummer_by_name(self, old_name: str, new_name: str, new_nummer: str):
        """Aktualisiert eine wichtige Telefonnummer anhand des Namens"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE wichtige_telefonnummern
            SET name = ?, nummer = ?, aktualisiert_am = CURRENT_TIMESTAMP
            WHERE name = ?
        """, (new_name, new_nummer, old_name))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    def delete_wichtige_telefonnummer(self, tel_id: int):
        """Löscht eine wichtige Telefonnummer"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM wichtige_telefonnummern WHERE id = ?", (tel_id,))
        conn.commit()
        conn.close()
    
    def delete_wichtige_telefonnummer_by_name(self, name: str):
        """Löscht eine wichtige Telefonnummer anhand des Namens"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM wichtige_telefonnummern WHERE name = ?", (name,))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    # ==================== TEAMPLANUNG ====================
    
    def save_teamplanung(self, zeitfenster: str, planning_data: dict):
        """
        Speichert eine Teamplanung für ein bestimmtes Zeitfenster in der Datenbank
        
        Args:
            zeitfenster: 'tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtdienst_frueh', 'nachtdienst_spaet'
            planning_data: Dict mit Team-IDs als Keys und Mitarbeiter-Listen als Values
                          {'vorfeld': [{'anzeigename': ..., 'dienst_kategorie': ..., ...}], ...}
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Lösche alte Einträge für dieses Zeitfenster
            cursor.execute("DELETE FROM teamplanung WHERE zeitfenster = ?", (zeitfenster,))
            
            # Füge neue Einträge hinzu
            for team_id, mitarbeiter_list in planning_data.items():
                for ma in mitarbeiter_list:
                    # Konvertiere datetime.time zu String wenn nötig
                    start_zeit = ma.get('start_zeit', '')
                    if start_zeit and hasattr(start_zeit, 'strftime'):
                        start_zeit = start_zeit.strftime('%H:%M:%S')
                    
                    end_zeit = ma.get('end_zeit', '')
                    if end_zeit and hasattr(end_zeit, 'strftime'):
                        end_zeit = end_zeit.strftime('%H:%M:%S')
                    
                    cursor.execute("""
                        INSERT OR REPLACE INTO teamplanung 
                        (zeitfenster, team_id, anzeigename, dienst_kategorie, start_zeit, end_zeit, mitarbeiter_id, aktualisiert_am)
                        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    """, (
                        zeitfenster,
                        team_id,
                        ma.get('anzeigename', ''),
                        ma.get('dienst_kategorie', ''),
                        start_zeit or '',
                        end_zeit or '',
                        ma.get('mitarbeiter_id', '')
                    ))
            
            conn.commit()
            print(f"✅ Teamplanung für '{zeitfenster}' in Datenbank gespeichert")
            return True
        except Exception as e:
            conn.rollback()
            print(f"❌ Fehler beim Speichern der Teamplanung: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            conn.close()
    
    def load_teamplanung(self, zeitfenster: str) -> dict:
        """
        Lädt eine Teamplanung aus der Datenbank
        
        Args:
            zeitfenster: 'tagdienst_vormittag', 'tagdienst_nachmittag', 'nachtdienst_frueh', 'nachtdienst_spaet'
        
        Returns:
            Dict mit Team-IDs als Keys und Mitarbeiter-Listen als Values
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT team_id, anzeigename, dienst_kategorie, start_zeit, end_zeit, mitarbeiter_id
                FROM teamplanung
                WHERE zeitfenster = ?
                ORDER BY team_id, anzeigename
            """, (zeitfenster,))
            
            # Gruppiere nach Team-ID
            result = {
                'vorfeld': [],
                'terminal': [],
                'c72': [],
                'bulmor': [],
                'springer': []
            }
            
            for row in cursor.fetchall():
                team_id = row[0]
                if team_id in result:
                    result[team_id].append({
                        'anzeigename': row[1],
                        'dienst_kategorie': row[2],
                        'start_zeit': row[3] if row[3] else '',
                        'end_zeit': row[4] if row[4] else '',
                        'mitarbeiter_id': row[5] if row[5] else ''
                    })
            
            return result
        except Exception as e:
            print(f"❌ Fehler beim Laden der Teamplanung: {e}")
            import traceback
            traceback.print_exc()
            return {'vorfeld': [], 'terminal': [], 'c72': [], 'bulmor': [], 'springer': []}
        finally:
            conn.close()
    
    def load_all_teamplanung(self) -> dict:
        """
        Lädt alle Teamplanungen aus der Datenbank
        
        Returns:
            Dict mit Zeitfenstern als Keys und Planning-Data als Values
        """
        return {
            'tagdienst_vormittag': self.load_teamplanung('tagdienst_vormittag'),
            'tagdienst_nachmittag': self.load_teamplanung('tagdienst_nachmittag'),
            'nachtdienst_frueh': self.load_teamplanung('nachtdienst_frueh'),
            'nachtdienst_spaet': self.load_teamplanung('nachtdienst_spaet')
        }
    
    # ==================== E-MOBBY FAHRER ====================
    
    def add_emobby_fahrer(self, nachname: str, vorname_initial: str = None) -> int:
        """Fügt einen E-Mobby-Fahrer hinzu"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO emobby_fahrer (nachname, vorname_initial)
                VALUES (?, ?)
            """, (nachname.strip(), vorname_initial.strip() if vorname_initial else None))
            
            fahrer_id = cursor.lastrowid
            conn.commit()
            return fahrer_id
        except sqlite3.IntegrityError:
            # Fahrer existiert bereits
            return None
        finally:
            conn.close()
    
    def remove_emobby_fahrer(self, fahrer_id: int) -> bool:
        """Entfernt einen E-Mobby-Fahrer"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM emobby_fahrer WHERE id = ?", (fahrer_id,))
        erfolg = cursor.rowcount > 0
        
        conn.commit()
        conn.close()
        return erfolg
    
    def get_all_emobby_fahrer(self) -> list:
        """Gibt alle E-Mobby-Fahrer zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, nachname, vorname_initial, erstellt_am
            FROM emobby_fahrer
            ORDER BY nachname, vorname_initial
        """)
        
        fahrer = []
        for row in cursor.fetchall():
            fahrer.append({
                'id': row[0],
                'nachname': row[1],
                'vorname_initial': row[2],
                'erstellt_am': row[3]
            })
        
        conn.close()
        return fahrer
    
    def is_emobby_fahrer(self, anzeigename: str) -> bool:
        """Prüft ob ein Mitarbeiter E-Mobby-Fahrer ist (basierend auf Anzeigename)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Anzeigename ist z.B. "Müller, M." oder "Müller"
        parts = anzeigename.split(',')
        nachname = parts[0].strip()
        vorname_initial = parts[1].strip() if len(parts) > 1 else None
        
        if vorname_initial:
            # Suche mit Nachname UND Vorname-Initial
            cursor.execute("""
                SELECT COUNT(*) FROM emobby_fahrer
                WHERE nachname = ? AND vorname_initial = ?
            """, (nachname, vorname_initial))
        else:
            # Suche nur mit Nachname
            cursor.execute("""
                SELECT COUNT(*) FROM emobby_fahrer
                WHERE nachname = ? AND vorname_initial IS NULL
            """, (nachname,))
        
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    
    def import_emobby_from_file(self, file_path: str) -> dict:
        """Importiert E-Mobby-Fahrer aus einer Textdatei"""
        import os
        
        if not os.path.exists(file_path):
            return {'erfolg': False, 'fehler': 'Datei nicht gefunden'}
        
        erfolg_count = 0
        duplikat_count = 0
        fehler = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    # Parse: "Nachname" oder "Nachname, V"
                    if ',' in line:
                        parts = line.split(',')
                        nachname = parts[0].strip()
                        vorname_initial = parts[1].strip()
                    else:
                        nachname = line.strip()
                        vorname_initial = None
                    
                    fahrer_id = self.add_emobby_fahrer(nachname, vorname_initial)
                    if fahrer_id:
                        erfolg_count += 1
                    else:
                        duplikat_count += 1
            
            return {
                'erfolg': True,
                'importiert': erfolg_count,
                'duplikate': duplikat_count,
                'fehler': fehler
            }
        except Exception as e:
            return {
                'erfolg': False,
                'fehler': str(e)
            }
    
    # ==================== DIENSTTYPEN ====================
    
    def add_diensttyp(self, kuerzel: str, name: str, typ: str, **kwargs) -> int:
        """Fügt einen neuen Diensttyp hinzu
        
        Args:
            kuerzel: Kürzel des Diensttyps (z.B. 'T', 'DT')
            name: Voller Name (z.B. 'Tagdienst')
            typ: 'betreuer' oder 'dispo'
            **kwargs: exportieren, uhrzeit_anzeigen, beschreibung, sortierung, aktiv
        
        Returns:
            ID des neuen Diensttyps oder None bei Fehler
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO diensttypen (kuerzel, name, typ, exportieren, uhrzeit_anzeigen, 
                                        beschreibung, sortierung, aktiv)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                kuerzel.upper(),
                name,
                typ.lower(),
                1 if kwargs.get('exportieren', True) else 0,
                1 if kwargs.get('uhrzeit_anzeigen', True) else 0,
                kwargs.get('beschreibung', ''),
                kwargs.get('sortierung', 0),
                1 if kwargs.get('aktiv', True) else 0
            ))
            
            diensttyp_id = cursor.lastrowid
            conn.commit()
            return diensttyp_id
            
        except sqlite3.IntegrityError:
            # Kürzel existiert bereits
            return None
        finally:
            conn.close()
    
    def get_all_diensttypen(self, nur_aktive: bool = True) -> List[Dict]:
        """Gibt alle Diensttypen zurück
        
        Args:
            nur_aktive: Wenn True, nur aktive Diensttypen
        
        Returns:
            Liste von Diensttyp-Dictionaries
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM diensttypen"
        if nur_aktive:
            query += " WHERE aktiv = 1"
        query += " ORDER BY sortierung, kuerzel"
        
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        
        diensttypen = []
        for row in rows:
            diensttypen.append({
                'id': row[0],
                'kuerzel': row[1],
                'name': row[2],
                'typ': row[3],
                'exportieren': bool(row[4]),
                'uhrzeit_anzeigen': bool(row[5]),
                'beschreibung': row[6] or '',
                'sortierung': row[7],
                'aktiv': bool(row[8]),
                'erstellt_am': row[9],
                'aktualisiert_am': row[10]
            })
        
        return diensttypen
    
    def get_diensttyp_by_kuerzel(self, kuerzel: str) -> Dict:
        """Gibt einen Diensttyp anhand des Kürzels zurück"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM diensttypen WHERE kuerzel = ? AND aktiv = 1", (kuerzel.upper(),))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return {
            'id': row[0],
            'kuerzel': row[1],
            'name': row[2],
            'typ': row[3],
            'exportieren': bool(row[4]),
            'uhrzeit_anzeigen': bool(row[5]),
            'beschreibung': row[6] or '',
            'sortierung': row[7],
            'aktiv': bool(row[8]),
            'erstellt_am': row[9],
            'aktualisiert_am': row[10]
        }
    
    def update_diensttyp(self, kuerzel: str, **kwargs) -> bool:
        """Aktualisiert einen Diensttyp
        
        Args:
            kuerzel: Kürzel des zu aktualisierenden Diensttyps
            **kwargs: name, typ, exportieren, uhrzeit_anzeigen, beschreibung, sortierung, aktiv
        
        Returns:
            True bei Erfolg, False bei Fehler
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Baue UPDATE Query dynamisch
        felder = []
        werte = []
        
        if 'name' in kwargs:
            felder.append('name = ?')
            werte.append(kwargs['name'])
        if 'typ' in kwargs:
            felder.append('typ = ?')
            werte.append(kwargs['typ'].lower())
        if 'exportieren' in kwargs:
            felder.append('exportieren = ?')
            werte.append(1 if kwargs['exportieren'] else 0)
        if 'uhrzeit_anzeigen' in kwargs:
            felder.append('uhrzeit_anzeigen = ?')
            werte.append(1 if kwargs['uhrzeit_anzeigen'] else 0)
        if 'beschreibung' in kwargs:
            felder.append('beschreibung = ?')
            werte.append(kwargs['beschreibung'])
        if 'sortierung' in kwargs:
            felder.append('sortierung = ?')
            werte.append(kwargs['sortierung'])
        if 'aktiv' in kwargs:
            felder.append('aktiv = ?')
            werte.append(1 if kwargs['aktiv'] else 0)
        
        if not felder:
            conn.close()
            return False
        
        felder.append('aktualisiert_am = CURRENT_TIMESTAMP')
        werte.append(kuerzel.upper())
        
        query = f"UPDATE diensttypen SET {', '.join(felder)} WHERE kuerzel = ?"
        
        try:
            cursor.execute(query, werte)
            conn.commit()
            erfolg = cursor.rowcount > 0
            conn.close()
            return erfolg
        except Exception:
            conn.close()
            return False
    
    def delete_diensttyp(self, kuerzel: str, soft_delete: bool = True) -> bool:
        """Löscht einen Diensttyp
        
        Args:
            kuerzel: Kürzel des zu löschenden Diensttyps
            soft_delete: Wenn True, nur als inaktiv markieren (Standard)
        
        Returns:
            True bei Erfolg, False bei Fehler
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if soft_delete:
                cursor.execute("""
                    UPDATE diensttypen 
                    SET aktiv = 0, aktualisiert_am = CURRENT_TIMESTAMP 
                    WHERE kuerzel = ?
                """, (kuerzel.upper(),))
            else:
                cursor.execute("DELETE FROM diensttypen WHERE kuerzel = ?", (kuerzel.upper(),))
            
            conn.commit()
            erfolg = cursor.rowcount > 0
            conn.close()
            return erfolg
            
        except Exception:
            conn.close()
            return False
    
    def get_diensttypen_by_typ(self, typ: str) -> List[str]:
        """Gibt Liste der Kürzel für einen bestimmten Typ zurück
        
        Args:
            typ: 'betreuer' oder 'dispo'
        
        Returns:
            Liste der Kürzel
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT kuerzel FROM diensttypen 
            WHERE typ = ? AND aktiv = 1 
            ORDER BY sortierung, kuerzel
        """, (typ.lower(),))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [row[0] for row in rows]
    
    # ==================== TEAMPLANUNGS-SNAPSHOTS ====================
    
    def save_teamplanung_snapshot(self, name: str, dienstplan_datum: str, teamplanung_daten: Dict, 
                                   toggle_zustaende: Dict, excel_datei: str = None, beschreibung: str = None) -> int:
        """Speichert einen Teamplanungs-Snapshot mit Toggle-Zuständen
        
        Args:
            name: Name des Snapshots (z.B. "Tagdienst", "Nachtdienst")
            dienstplan_datum: Datum des Dienstplans (YYYY-MM-DD)
            teamplanung_daten: Dict mit Teamplanung-Daten {'tagdienst_vormittag': [...], 'nachtdienst_frueh': [...], ...}
            toggle_zustaende: Dict mit Toggle-Zuständen pro Team {'tag_vorfeld': True, 'nacht_terminal': False, ...}
            excel_datei: Optional: Pfad zur Excel-Datei
            beschreibung: Optional: Beschreibung
        
        Returns:
            ID des Snapshots oder None bei Fehler
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Prüfe ob Snapshot bereits existiert
            cursor.execute("""
                SELECT id FROM teamplanung_snapshots 
                WHERE name = ? AND dienstplan_datum = ?
            """, (name, dienstplan_datum))
            
            existing = cursor.fetchone()
            
            if existing:
                # Aktualisiere bestehenden Snapshot
                snapshot_id = existing[0]
                cursor.execute("""
                    UPDATE teamplanung_snapshots 
                    SET excel_datei = ?,
                        beschreibung = ?,
                        tag_vorfeld_toggle = ?,
                        tag_terminal_toggle = ?,
                        tag_c72_toggle = ?,
                        tag_bulmor_toggle = ?,
                        tag_springer_toggle = ?,
                        nacht_vorfeld_toggle = ?,
                        nacht_terminal_toggle = ?,
                        nacht_c72_toggle = ?,
                        nacht_bulmor_toggle = ?,
                        nacht_springer_toggle = ?
                    WHERE id = ?
                """, (
                    excel_datei,
                    beschreibung,
                    1 if toggle_zustaende.get('tag_vorfeld', False) else 0,
                    1 if toggle_zustaende.get('tag_terminal', False) else 0,
                    1 if toggle_zustaende.get('tag_c72', False) else 0,
                    1 if toggle_zustaende.get('tag_bulmor', False) else 0,
                    1 if toggle_zustaende.get('tag_springer', False) else 0,
                    1 if toggle_zustaende.get('nacht_vorfeld', False) else 0,
                    1 if toggle_zustaende.get('nacht_terminal', False) else 0,
                    1 if toggle_zustaende.get('nacht_c72', False) else 0,
                    1 if toggle_zustaende.get('nacht_bulmor', False) else 0,
                    1 if toggle_zustaende.get('nacht_springer', False) else 0,
                    snapshot_id
                ))
                
                # Lösche alte Daten
                cursor.execute("DELETE FROM teamplanung_snapshot_daten WHERE snapshot_id = ?", (snapshot_id,))
            else:
                # Erstelle neuen Snapshot
                cursor.execute("""
                    INSERT INTO teamplanung_snapshots 
                    (name, dienstplan_datum, excel_datei, beschreibung,
                     tag_vorfeld_toggle, tag_terminal_toggle, tag_c72_toggle, tag_bulmor_toggle, tag_springer_toggle,
                     nacht_vorfeld_toggle, nacht_terminal_toggle, nacht_c72_toggle, nacht_bulmor_toggle, nacht_springer_toggle)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    name,
                    dienstplan_datum,
                    excel_datei,
                    beschreibung,
                    1 if toggle_zustaende.get('tag_vorfeld', False) else 0,
                    1 if toggle_zustaende.get('tag_terminal', False) else 0,
                    1 if toggle_zustaende.get('tag_c72', False) else 0,
                    1 if toggle_zustaende.get('tag_bulmor', False) else 0,
                    1 if toggle_zustaende.get('tag_springer', False) else 0,
                    1 if toggle_zustaende.get('nacht_vorfeld', False) else 0,
                    1 if toggle_zustaende.get('nacht_terminal', False) else 0,
                    1 if toggle_zustaende.get('nacht_c72', False) else 0,
                    1 if toggle_zustaende.get('nacht_bulmor', False) else 0,
                    1 if toggle_zustaende.get('nacht_springer', False) else 0
                ))
                
                snapshot_id = cursor.lastrowid
            
            # Speichere Teamplanungs-Daten
            print(f"\n🔍 DEBUG DB-Speicherung - Snapshot ID {snapshot_id}:")
            print(f"   teamplanung_daten keys: {list(teamplanung_daten.keys())}")
            total_saved = 0
            for zeitfenster, mitarbeiter_liste in teamplanung_daten.items():
                print(f"   {zeitfenster}: {len(mitarbeiter_liste)} Mitarbeiter")
                for ma in mitarbeiter_liste:
                    cursor.execute("""
                        INSERT INTO teamplanung_snapshot_daten 
                        (snapshot_id, zeitfenster, team_id, anzeigename, dienst_kategorie, start_zeit, end_zeit, mitarbeiter_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        snapshot_id,
                        zeitfenster,
                        ma.get('team_id', ''),
                        ma.get('anzeigename', ''),
                        ma.get('dienst_kategorie', ''),
                        ma.get('start_zeit', ''),
                        ma.get('end_zeit', ''),
                        ma.get('mitarbeiter_id', '')
                    ))
                    total_saved += 1
            print(f"   ✅ Total: {total_saved} Einträge in DB gespeichert\n")
            
            conn.commit()
            return snapshot_id
            
        except Exception as e:
            conn.rollback()
            print(f"Fehler beim Speichern des Snapshots: {e}")
            return None
        finally:
            conn.close()
    
    def get_all_teamplanung_snapshots(self) -> List[Dict]:
        """Gibt alle gespeicherten Teamplanungs-Snapshots zurück
        
        Returns:
            Liste von Snapshot-Dictionaries
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name, dienstplan_datum, excel_datei, beschreibung,
                   tag_vorfeld_toggle, tag_terminal_toggle, tag_c72_toggle, tag_bulmor_toggle, tag_springer_toggle,
                   nacht_vorfeld_toggle, nacht_terminal_toggle, nacht_c72_toggle, nacht_bulmor_toggle, nacht_springer_toggle,
                   erstellt_am
            FROM teamplanung_snapshots
            ORDER BY dienstplan_datum DESC, erstellt_am DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        
        snapshots = []
        for row in rows:
            snapshots.append({
                'id': row[0],
                'name': row[1],
                'dienstplan_datum': row[2],
                'excel_datei': row[3],
                'beschreibung': row[4] or '',
                'toggle_zustaende': {
                    'tag_vorfeld': bool(row[5]),
                    'tag_terminal': bool(row[6]),
                    'tag_c72': bool(row[7]),
                    'tag_bulmor': bool(row[8]),
                    'tag_springer': bool(row[9]),
                    'nacht_vorfeld': bool(row[10]),
                    'nacht_terminal': bool(row[11]),
                    'nacht_c72': bool(row[12]),
                    'nacht_bulmor': bool(row[13]),
                    'nacht_springer': bool(row[14])
                },
                'erstellt_am': row[15]
            })
        
        return snapshots
    
    def load_teamplanung_snapshot(self, snapshot_id: int) -> Dict:
        """Lädt einen Teamplanungs-Snapshot
        
        Args:
            snapshot_id: ID des Snapshots
        
        Returns:
            Dict mit Snapshot-Daten und Teamplanung
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Lade Snapshot-Metadaten
        cursor.execute("""
            SELECT id, name, dienstplan_datum, excel_datei, beschreibung,
                   tag_vorfeld_toggle, tag_terminal_toggle, tag_c72_toggle, tag_bulmor_toggle, tag_springer_toggle,
                   nacht_vorfeld_toggle, nacht_terminal_toggle, nacht_c72_toggle, nacht_bulmor_toggle, nacht_springer_toggle,
                   erstellt_am
            FROM teamplanung_snapshots
            WHERE id = ?
        """, (snapshot_id,))
        
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return None
        
        snapshot = {
            'id': row[0],
            'name': row[1],
            'dienstplan_datum': row[2],
            'excel_datei': row[3],
            'beschreibung': row[4] or '',
            'toggle_zustaende': {
                'tag_vorfeld': bool(row[5]),
                'tag_terminal': bool(row[6]),
                'tag_c72': bool(row[7]),
                'tag_bulmor': bool(row[8]),
                'tag_springer': bool(row[9]),
                'nacht_vorfeld': bool(row[10]),
                'nacht_terminal': bool(row[11]),
                'nacht_c72': bool(row[12]),
                'nacht_bulmor': bool(row[13]),
                'nacht_springer': bool(row[14])
            },
            'erstellt_am': row[15]
        }
        
        # Lade Teamplanungs-Daten
        cursor.execute("""
            SELECT zeitfenster, team_id, anzeigename, dienst_kategorie, start_zeit, end_zeit, mitarbeiter_id
            FROM teamplanung_snapshot_daten
            WHERE snapshot_id = ?
        """, (snapshot_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Gruppiere nach Zeitfenster UND Team-ID (für Excel-Export Format)
        teamplanung_daten = {}
        for row in rows:
            zeitfenster = row[0]
            team_id = row[1]
            
            # Erstelle Zeitfenster-Dict falls noch nicht vorhanden
            if zeitfenster not in teamplanung_daten:
                teamplanung_daten[zeitfenster] = {}
            
            # Erstelle Team-Liste falls noch nicht vorhanden
            if team_id not in teamplanung_daten[zeitfenster]:
                teamplanung_daten[zeitfenster][team_id] = []
            
            # Füge Mitarbeiter zur Team-Liste hinzu
            teamplanung_daten[zeitfenster][team_id].append({
                'team_id': team_id,
                'anzeigename': row[2],
                'dienst_kategorie': row[3],
                'start_zeit': row[4],
                'end_zeit': row[5],
                'mitarbeiter_id': row[6]
            })
        
        snapshot['teamplanung_daten'] = teamplanung_daten
        
        return snapshot
    
    def delete_teamplanung_snapshot(self, snapshot_id: int) -> bool:
        """Löscht einen Teamplanungs-Snapshot
        
        Args:
            snapshot_id: ID des Snapshots
        
        Returns:
            True bei Erfolg
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("DELETE FROM teamplanung_snapshots WHERE id = ?", (snapshot_id,))
            conn.commit()
            erfolg = cursor.rowcount > 0
            conn.close()
            return erfolg
        except Exception:
            conn.close()
            return False


if __name__ == "__main__":
    # Test der Datenbank
    db = DatabaseHandler()
    
    print("✓ Datenbank initialisiert")
    print(f"✓ Datenbankdatei: {db.db_file}")
    
    # Test-Daten einfügen
    try:
        fz_id = db.add_fahrzeug("K-DRK 1234", "RTW")
        print(f"✓ Fahrzeug hinzugefügt: ID {fz_id}")
        
        ma_id = db.add_mitarbeiter("Mustermann", "Max", "Rettungssanitäter")
        print(f"✓ Mitarbeiter hinzugefügt: ID {ma_id}")
        
        ereignis_id = db.add_ereignis(
            "Wartung fällig",
            "fahrzeug",
            beschreibung="Jahreswartung durchführen",
            prioritaet="hoch",
            fahrzeug_id=fz_id
        )
        print(f"✓ Ereignis hinzugefügt: ID {ereignis_id}")
        
        print("\n✓ Alle Tests erfolgreich!")
        
    except Exception as e:
        print(f"✗ Fehler beim Testen: {e}")
