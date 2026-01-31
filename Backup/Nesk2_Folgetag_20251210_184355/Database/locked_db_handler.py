"""
Wrapper für DB-Handler mit automatischem Locking
Alle Schreib-Operationen werden mit Datenbank-Lock koordiniert
"""

from Database.db_handler import DatabaseHandler
from Database.app_lock import DatabaseLock
import customtkinter as ctk
from tkinter import messagebox
import threading


class LockedDatabaseHandler:
    """
    Wrapper um DatabaseHandler mit automatischem Locking
    Zeigt Status-Fenster während des Wartens auf DB-Zugriff
    """
    
    def __init__(self, db_lock: DatabaseLock, parent_window=None):
        """
        Args:
            db_lock: DatabaseLock-Instanz
            parent_window: Hauptfenster (für Status-Dialog)
        """
        self.db = DatabaseHandler()
        self.db_lock = db_lock
        self.parent = parent_window
        self.status_window = None
        self.status_label = None
    
    def _show_status(self, message, is_waiting):
        """Zeigt/aktualisiert Status-Fenster"""
        if is_waiting:
            if not self.status_window or not self.status_window.winfo_exists():
                # Erstelle Status-Fenster
                self.status_window = ctk.CTkToplevel(self.parent)
                self.status_window.title("Datenbankzugriff")
                self.status_window.geometry("500x200")
                self.status_window.resizable(False, False)
                
                # Zentriere Fenster
                self.status_window.update_idletasks()
                x = (self.status_window.winfo_screenwidth() // 2) - (500 // 2)
                y = (self.status_window.winfo_screenheight() // 2) - (200 // 2)
                self.status_window.geometry(f"500x200+{x}+{y}")
                
                # Immer im Vordergrund
                self.status_window.attributes('-topmost', True)
                self.status_window.grab_set()
                
                # Icon
                icon_label = ctk.CTkLabel(
                    self.status_window,
                    text="⏳",
                    font=("Arial", 48)
                )
                icon_label.pack(pady=(20, 10))
                
                # Status-Text
                self.status_label = ctk.CTkLabel(
                    self.status_window,
                    text=message,
                    font=("Arial", 12),
                    wraplength=450
                )
                self.status_label.pack(pady=10)
            else:
                # Aktualisiere Text
                if self.status_label:
                    self.status_label.configure(text=message)
        else:
            # Schließe Status-Fenster
            if self.status_window and self.status_window.winfo_exists():
                self.status_window.grab_release()
                self.status_window.destroy()
                self.status_window = None
                self.status_label = None
    
    def _execute_with_lock(self, operation_name, func, *args, **kwargs):
        """
        Führt Funktion mit Datenbank-Lock aus
        
        Args:
            operation_name: Name der Operation (für Benutzer-Info)
            func: Auszuführende Funktion
            *args, **kwargs: Parameter für die Funktion
        
        Returns:
            Rückgabewert der Funktion
        """
        result = None
        error = None
        lock_acquired = False
        
        def status_callback(msg, waiting):
            """Callback für Lock-Status-Updates"""
            if self.parent and self.parent.winfo_exists():
                # Führe GUI-Update im Main-Thread aus
                self.parent.after(0, lambda: self._show_status(msg, waiting))
        
        # Versuche Lock zu erwerben (wartet automatisch)
        lock_acquired = self.db_lock.acquire_lock(
            operation=operation_name,
            wait=True,
            callback=status_callback
        )
        
        if lock_acquired:
            try:
                # Führe Operation aus
                result = func(*args, **kwargs)
            except Exception as e:
                error = e
            finally:
                # Lock freigeben
                self.db_lock.release_lock()
                
                # Status-Fenster schließen
                if self.parent and self.parent.winfo_exists():
                    self.parent.after(0, lambda: self._show_status("", False))
        else:
            error = Exception("Konnte Datenbank-Lock nicht erwerben")
        
        if error:
            raise error
        
        return result
    
    # ==================== LESE-OPERATIONEN (ohne Lock) ====================
    
    def hole_alle_fahrzeuge(self):
        """Liest Fahrzeuge (kein Lock benötigt)"""
        return self.db.hole_alle_fahrzeuge()
    
    def hole_fahrzeug_by_id(self, fahrzeug_id):
        """Liest einzelnes Fahrzeug (kein Lock benötigt)"""
        return self.db.hole_fahrzeug_by_id(fahrzeug_id)
    
    def hole_ereignisse(self, limit=10, offset=0):
        """Liest Ereignisse (kein Lock benötigt)"""
        return self.db.hole_ereignisse(limit, offset)
    
    def hole_alle_mitarbeiter(self):
        """Liest Mitarbeiter (kein Lock benötigt)"""
        return self.db.hole_alle_mitarbeiter()
    
    def hole_mitarbeiter_by_id(self, mitarbeiter_id):
        """Liest einzelnen Mitarbeiter (kein Lock benötigt)"""
        return self.db.hole_mitarbeiter_by_id(mitarbeiter_id)
    
    def hole_drucksachen(self):
        """Liest Drucksachen (kein Lock benötigt)"""
        return self.db.hole_drucksachen()
    
    def hole_fahrzeug_historie(self, fahrzeug_id, limit=50):
        """Liest Fahrzeug-Historie (kein Lock benötigt)"""
        return self.db.hole_fahrzeug_historie(fahrzeug_id, limit)
    
    def suche_mitarbeiter(self, suchtext):
        """Sucht Mitarbeiter (kein Lock benötigt)"""
        return self.db.suche_mitarbeiter(suchtext)
    
    # ==================== SCHREIB-OPERATIONEN (mit Lock) ====================
    
    def speichere_fahrzeug(self, fahrzeug_data):
        """Speichert Fahrzeug mit automatischem Lock"""
        return self._execute_with_lock(
            "Fahrzeug speichern",
            self.db.speichere_fahrzeug,
            fahrzeug_data
        )
    
    def loesche_fahrzeug(self, fahrzeug_id):
        """Löscht Fahrzeug mit automatischem Lock"""
        return self._execute_with_lock(
            "Fahrzeug löschen",
            self.db.loesche_fahrzeug,
            fahrzeug_id
        )
    
    def speichere_ereignis(self, ereignis_data):
        """Speichert Ereignis mit automatischem Lock"""
        return self._execute_with_lock(
            "Ereignis speichern",
            self.db.speichere_ereignis,
            ereignis_data
        )
    
    def speichere_mitarbeiter(self, mitarbeiter_data):
        """Speichert Mitarbeiter mit automatischem Lock"""
        return self._execute_with_lock(
            "Mitarbeiter speichern",
            self.db.speichere_mitarbeiter,
            mitarbeiter_data
        )
    
    def loesche_mitarbeiter(self, mitarbeiter_id):
        """Löscht Mitarbeiter mit automatischem Lock"""
        return self._execute_with_lock(
            "Mitarbeiter löschen",
            self.db.loesche_mitarbeiter,
            mitarbeiter_id
        )
    
    def speichere_drucksache(self, drucksache_data):
        """Speichert Drucksache mit automatischem Lock"""
        return self._execute_with_lock(
            "Drucksache speichern",
            self.db.speichere_drucksache,
            drucksache_data
        )
    
    def loesche_drucksache(self, drucksache_id):
        """Löscht Drucksache mit automatischem Lock"""
        return self._execute_with_lock(
            "Drucksache löschen",
            self.db.loesche_drucksache,
            drucksache_id
        )
    
    def speichere_fahrzeug_ereignis(self, ereignis_data):
        """Speichert Fahrzeug-Ereignis mit automatischem Lock"""
        return self._execute_with_lock(
            "Fahrzeug-Ereignis speichern",
            self.db.speichere_fahrzeug_ereignis,
            ereignis_data
        )
    
    def importiere_aus_excel(self, file_path, datentyp):
        """Importiert aus Excel mit automatischem Lock"""
        return self._execute_with_lock(
            f"{datentyp} importieren",
            self.db.importiere_aus_excel,
            file_path,
            datentyp
        )
    
    def ereignis_als_erledigt_markieren(self, ereignis_id):
        """Markiert Ereignis als erledigt mit automatischem Lock"""
        return self._execute_with_lock(
            "Ereignis als erledigt markieren",
            self.db.ereignis_als_erledigt_markieren,
            ereignis_id
        )
    
    def ereignis_wiederoeffnen(self, ereignis_id):
        """Öffnet Ereignis wieder mit automatischem Lock"""
        return self._execute_with_lock(
            "Ereignis wiedereröffnen",
            self.db.ereignis_wiederoeffnen,
            ereignis_id
        )
    
    def get_geloeschte_ereignisse(self):
        """Gibt gelöschte Ereignisse zurück (Papierkorb) - Lesezugriff"""
        return self.db.get_geloeschte_ereignisse()
    
    def ereignis_wiederherstellen(self, ereignis_id):
        """Stellt gelöschtes Ereignis wieder her mit automatischem Lock"""
        return self._execute_with_lock(
            "Ereignis wiederherstellen",
            self.db.ereignis_wiederherstellen,
            ereignis_id
        )
    
    def update_mitarbeiter_team_status(self, mitarbeiter_id, team, status):
        """Aktualisiert Team-Status eines Mitarbeiters mit automatischem Lock"""
        return self._execute_with_lock(
            f"Team-Status '{team}' aktualisieren",
            self.db.update_mitarbeiter_team_status,
            mitarbeiter_id,
            team,
            status
        )
    
    def get_team_mitarbeiter(self, team):
        """Gibt Mitarbeiter eines Teams zurück - Lesezugriff"""
        return self.db.get_team_mitarbeiter(team)

