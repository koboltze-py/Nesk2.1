"""
Haupteinstiegspunkt für die Nesk2-Anwendung
"""
import sys
from pathlib import Path

# Projektpfad zum Python-Path hinzufügen
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from Gui.main_window import MainWindow
from Database.app_lock import DatabaseLock


def main():
    """Hauptfunktion zum Starten der Anwendung"""
    
    # Erstelle Datenbank-Lock-Instanz
    db_lock = DatabaseLock(lock_dir=project_root / "Database")
    
    # Hauptfenster erstellen und anzeigen (kein Lock-Check beim Start)
    app = MainWindow()
    app.db_lock = db_lock  # Lock an App übergeben
    app.setup_db_lock()    # Initialisiere Locked DB Handler
    
    print("🚀 NESK2 gestartet - App kann parallel auf mehreren PCs laufen")
    print("📊 Datenbank-Schreibzugriffe werden automatisch koordiniert")
    
    try:
        app.mainloop()
    finally:
        # Lock beim Beenden freigeben (falls gehalten)
        if hasattr(app, 'db_lock'):
            app.db_lock.release_lock()
            print("Datenbank-Lock freigegeben")


if __name__ == "__main__":
    main()
