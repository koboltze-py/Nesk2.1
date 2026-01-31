"""
Datenbank-Lock-Mechanismus für Multi-PC Zugriff
Koordiniert Datenbank-Schreibzugriffe zwischen mehreren PCs
App kann parallel laufen, aber nur ein PC kann gleichzeitig in DB schreiben
"""

import os
import socket
import time
from datetime import datetime
from pathlib import Path
import json


class DatabaseLock:
    """Verwaltet Datenbank-Lock für koordinierten Schreibzugriff"""
    
    def __init__(self, lock_dir=None):
        """
        Initialisiert den Datenbank-Lock
        
        Args:
            lock_dir: Verzeichnis für Lock-Datei (Standard: Database/)
        """
        if lock_dir is None:
            lock_dir = Path(__file__).parent
        else:
            lock_dir = Path(lock_dir)
        
        self.lock_file = lock_dir / ".db.lock"
        self.pc_name = socket.gethostname()
        self.user_name = os.getenv('USERNAME', 'Unbekannt')
        self.lock_timeout = 30  # 30 Sekunden (kurz für DB-Operationen)
        self.max_wait_time = 60  # Max 60 Sekunden warten
    
    def acquire_lock(self, operation="Datenbank-Operation", wait=True, callback=None):
        """
        Versucht Lock zu erwerben - wartet automatisch wenn besetzt
        
        Args:
            operation: Name der Operation (für Benutzer-Feedback)
            wait: Wenn True, wartet auf Lock-Freigabe
            callback: Funktion für Status-Updates (callback(message, waiting))
        
        Returns:
            bool: True wenn Lock erfolgreich erworben
        """
        start_time = time.time()
        attempt = 0
        
        while True:
            attempt += 1
            
            # Prüfe ob Lock existiert
            if self.lock_file.exists():
                try:
                    with open(self.lock_file, 'r', encoding='utf-8') as f:
                        lock_data = json.load(f)
                    
                    lock_time = datetime.fromisoformat(lock_data['timestamp'])
                    time_diff = (datetime.now() - lock_time).total_seconds()
                    
                    # Prüfe ob Lock von diesem PC ist
                    if lock_data['pc_name'] == self.pc_name:
                        # Eigener Lock - erneuern
                        self._write_lock(operation)
                        if callback:
                            callback(f"✅ Zugriff gewährt", False)
                        return True
                    
                    # Lock von anderem PC - prüfe Timeout
                    if time_diff >= self.lock_timeout:
                        # Lock ist abgelaufen
                        self._write_lock(operation)
                        if callback:
                            callback(f"✅ Zugriff gewährt (Timeout)", False)
                        return True
                    
                    # Lock ist aktiv - warten wenn erlaubt
                    if not wait:
                        if callback:
                            callback(f"❌ Zugriff blockiert von {lock_data['pc_name']}", False)
                        return False
                    
                    # Prüfe maximale Wartezeit
                    elapsed = time.time() - start_time
                    if elapsed >= self.max_wait_time:
                        if callback:
                            callback(f"⏱️ Timeout - Zugriff erzwungen", False)
                        self._write_lock(operation)
                        return True
                    
                    # Warte und informiere Benutzer
                    remaining = self.lock_timeout - time_diff
                    if callback:
                        msg = (
                            f"⏳ Warte auf Datenbankzugriff...\n"
                            f"PC: {lock_data['pc_name']} | {lock_data['user_name']}\n"
                            f"Operation: {lock_data.get('operation', 'Unbekannt')}\n"
                            f"Noch ca. {int(remaining)} Sekunden"
                        )
                        callback(msg, True)
                    
                    time.sleep(1)  # 1 Sekunde warten
                    continue
                    
                except Exception as e:
                    # Fehlerhafte Lock-Datei - überschreiben
                    self._write_lock(operation)
                    if callback:
                        callback(f"✅ Zugriff gewährt (Lock repariert)", False)
                    return True
            else:
                # Kein Lock vorhanden - erstellen
                self._write_lock(operation)
                if callback:
                    callback(f"✅ Zugriff gewährt", False)
                return True
    
    def release_lock(self):
        """
        Gibt Lock frei (löscht Lock-Datei)
        
        Returns:
            bool: True wenn erfolgreich
        """
        try:
            if self.lock_file.exists():
                # Prüfe ob Lock von diesem PC ist
                with open(self.lock_file, 'r', encoding='utf-8') as f:
                    lock_data = json.load(f)
                
                if lock_data['pc_name'] == self.pc_name:
                    self.lock_file.unlink()
                    return True
                else:
                    # Lock gehört anderem PC - nicht löschen
                    return False
            return True
        except Exception as e:
            print(f"Fehler beim Freigeben des Locks: {e}")
            return False
    
    def _write_lock(self, operation="Operation"):
        """Schreibt Lock-Datei"""
        lock_data = {
            'pc_name': self.pc_name,
            'user_name': self.user_name,
            'timestamp': datetime.now().isoformat(),
            'operation': operation
        }
        
        try:
            with open(self.lock_file, 'w', encoding='utf-8') as f:
                json.dump(lock_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Fehler beim Schreiben der Lock-Datei: {e}")
    
    def get_lock_info(self):
        """
        Liest Lock-Informationen
        
        Returns:
            dict or None: Lock-Informationen oder None
        """
        if not self.lock_file.exists():
            return None
        
        try:
            with open(self.lock_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return None


def test_lock():
    """Test-Funktion für Lock-Mechanismus"""
    print("=== Datenbank-Lock Test ===\n")
    
    lock = DatabaseLock()
    print(f"PC: {lock.pc_name}")
    print(f"Benutzer: {lock.user_name}\n")
    
    # Test 1: Einfacher Lock
    print("Test 1: Einfacher Lock")
    success = lock.acquire_lock("Test-Operation", wait=False)
    if success:
        print("✅ Lock erworben!")
        time.sleep(2)
        lock.release_lock()
        print("✅ Lock freigegeben!\n")
    
    # Test 2: Simuliere anderen PC
    print("Test 2: Simuliere Lock von anderem PC")
    original_pc = lock.pc_name
    lock.pc_name = "ANDERER-PC"
    lock._write_lock("Lange Operation")
    lock.pc_name = original_pc
    
    print("⏳ Versuche Lock zu erwerben (sollte warten)...")
    
    def status_callback(msg, waiting):
        print(f"  {msg}")
    
    success = lock.acquire_lock("Meine Operation", wait=True, callback=status_callback)
    if success:
        print("✅ Lock nach Warten erworben!")
        lock.release_lock()
    
    print("\n✅ Test abgeschlossen!")


if __name__ == "__main__":
    test_lock()
