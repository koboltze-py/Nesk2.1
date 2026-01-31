"""
Haupteinstiegspunkt für die Nesk2-Anwendung
"""
import sys
from pathlib import Path

# Projektpfad zum Python-Path hinzufügen
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from Gui.main_window import MainWindow


def main():
    """Hauptfunktion zum Starten der Anwendung"""
    # Hauptfenster erstellen und anzeigen
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
