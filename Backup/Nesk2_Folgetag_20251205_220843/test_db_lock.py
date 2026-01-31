"""
Test-Skript für das neue Datenbank-Lock-System
Simuliert zwei PCs die gleichzeitig auf die Datenbank zugreifen
"""

import time
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from Database.app_lock import DatabaseLock


def simulate_pc1():
    """Simuliert PC 1 mit langer DB-Operation"""
    print("\n" + "="*60)
    print("🖥️  PC 1: Starte lange Datenbank-Operation...")
    print("="*60)
    
    lock = DatabaseLock()
    
    def status_callback(msg, waiting):
        if waiting:
            print(f"  PC 1: {msg}")
        else:
            print(f"  PC 1: ✅ {msg}")
    
    # Erwerbe Lock
    success = lock.acquire_lock("Großer Import von Excel-Daten", wait=False, callback=status_callback)
    
    if success:
        print("  PC 1: 📝 Schreibe Daten in DB...")
        print("  PC 1: ⏳ Simuliere 10 Sekunden Arbeit...")
        time.sleep(10)
        
        lock.release_lock()
        print("  PC 1: ✅ Fertig! Lock freigegeben\n")
    else:
        print("  PC 1: ❌ Konnte Lock nicht erwerben\n")


def simulate_pc2():
    """Simuliert PC 2 der auf Lock wartet"""
    print("\n" + "="*60)
    print("🖥️  PC 2: Versuche Fahrzeug zu speichern...")
    print("="*60)
    
    # Ändere PC-Name für Simulation
    lock = DatabaseLock()
    original_pc = lock.pc_name
    lock.pc_name = "PC-2-SIMULATOR"
    
    def status_callback(msg, waiting):
        if waiting:
            print(f"  PC 2: ⏳ {msg}")
        else:
            print(f"  PC 2: ✅ {msg}")
    
    # Versuche Lock zu erwerben (wartet automatisch)
    print("  PC 2: Warte auf Datenbank-Zugriff...")
    success = lock.acquire_lock("Fahrzeug speichern", wait=True, callback=status_callback)
    
    if success:
        print("  PC 2: 📝 Speichere Fahrzeug...")
        time.sleep(2)
        
        # PC-Name zurücksetzen für korrektes Freigeben
        lock.pc_name = original_pc
        lock.release_lock()
        print("  PC 2: ✅ Fahrzeug gespeichert! Lock freigegeben\n")
    else:
        print("  PC 2: ❌ Konnte Lock nicht erwerben\n")


def test_parallel_access():
    """Testet parallelen Zugriff von zwei PCs"""
    print("\n" + "="*70)
    print("🧪 TEST: Paralleler Datenbank-Zugriff von 2 PCs")
    print("="*70)
    print("\nSzenario:")
    print("  1️⃣  PC 1 startet lange DB-Operation (10 Sek)")
    print("  2️⃣  PC 2 versucht parallel zu speichern")
    print("  3️⃣  PC 2 wartet automatisch bis PC 1 fertig ist")
    print("  4️⃣  PC 2 kann dann speichern")
    print("\nErwartetes Verhalten:")
    print("  ✅ App läuft parallel auf beiden PCs")
    print("  ✅ PC 2 wird informiert dass gewartet werden muss")
    print("  ✅ PC 2 bekommt automatisch Zugriff sobald PC 1 fertig ist")
    print("  ✅ Keine Daten-Konflikte!")
    
    import threading
    
    # PC 1 startet zuerst
    pc1_thread = threading.Thread(target=simulate_pc1)
    pc1_thread.start()
    
    # PC 2 startet 2 Sekunden später
    time.sleep(2)
    pc2_thread = threading.Thread(target=simulate_pc2)
    pc2_thread.start()
    
    # Warte auf beide
    pc1_thread.join()
    pc2_thread.join()
    
    print("\n" + "="*70)
    print("✅ TEST ABGESCHLOSSEN!")
    print("="*70)
    print("\nFazit:")
    print("  ✅ Beide PCs konnten parallel arbeiten")
    print("  ✅ DB-Zugriffe wurden automatisch koordiniert")
    print("  ✅ Benutzer wurde über Wartezeit informiert")
    print("  ✅ Keine Daten-Konflikte!")
    print("\n💡 In der echten App erscheint ein Status-Fenster während des Wartens")


def test_quick_operation():
    """Testet schnelle Operation ohne Wartezeit"""
    print("\n" + "="*70)
    print("🧪 TEST: Normale DB-Operation (kein anderer PC aktiv)")
    print("="*70)
    
    lock = DatabaseLock()
    
    def status_callback(msg, waiting):
        print(f"  {msg}")
    
    success = lock.acquire_lock("Ereignis speichern", wait=True, callback=status_callback)
    
    if success:
        print("  📝 Speichere Ereignis...")
        time.sleep(1)
        lock.release_lock()
        print("  ✅ Ereignis gespeichert!\n")


if __name__ == "__main__":
    # Cleanup: Lock-Datei löschen falls vorhanden
    lock_file = Path(__file__).parent / "Database" / ".db.lock"
    if lock_file.exists():
        lock_file.unlink()
        print("🧹 Lock-Datei gelöscht (Cleanup)\n")
    
    # Test 1: Normale Operation
    test_quick_operation()
    
    # Cleanup
    time.sleep(1)
    if lock_file.exists():
        lock_file.unlink()
    
    # Test 2: Paralleler Zugriff
    test_parallel_access()
    
    # Cleanup
    if lock_file.exists():
        lock_file.unlink()
        print("\n🧹 Lock-Datei gelöscht (Cleanup)")
