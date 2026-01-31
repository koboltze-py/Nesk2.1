"""
Hilfsfunktionen zum Extrahieren von Datumsinformationen aus Excel-Dateinamen
"""
import re
from datetime import datetime
from pathlib import Path
from typing import Optional


def extract_date_from_filename(filepath: str) -> Optional[str]:
    """Extrahiert Datum aus Excel-Dateinamen
    
    Unterstützte Formate:
    - DD.MM.YYYY.xlsx (z.B. 01.11.2025.xlsx)
    - YYYY-MM-DD.xlsx (z.B. 2025-11-01.xlsx)
    - DD_MM_YYYY.xlsx (z.B. 01_11_2025.xlsx)
    
    Args:
        filepath: Pfad zur Excel-Datei
    
    Returns:
        Datum im Format YYYY-MM-DD oder None
    """
    filename = Path(filepath).stem  # Dateiname ohne Extension
    
    # Muster 1: DD.MM.YYYY
    pattern1 = r'(\d{2})\.(\d{2})\.(\d{4})'
    match = re.search(pattern1, filename)
    if match:
        day, month, year = match.groups()
        try:
            date_obj = datetime(int(year), int(month), int(day))
            return date_obj.strftime('%Y-%m-%d')
        except ValueError:
            pass
    
    # Muster 2: YYYY-MM-DD
    pattern2 = r'(\d{4})-(\d{2})-(\d{2})'
    match = re.search(pattern2, filename)
    if match:
        year, month, day = match.groups()
        try:
            date_obj = datetime(int(year), int(month), int(day))
            return date_obj.strftime('%Y-%m-%d')
        except ValueError:
            pass
    
    # Muster 3: DD_MM_YYYY
    pattern3 = r'(\d{2})_(\d{2})_(\d{4})'
    match = re.search(pattern3, filename)
    if match:
        day, month, year = match.groups()
        try:
            date_obj = datetime(int(year), int(month), int(day))
            return date_obj.strftime('%Y-%m-%d')
        except ValueError:
            pass
    
    return None


def format_date_german(date_string: str) -> str:
    """Formatiert Datum von YYYY-MM-DD zu DD.MM.YYYY
    
    Args:
        date_string: Datum im Format YYYY-MM-DD
    
    Returns:
        Datum im Format DD.MM.YYYY
    """
    try:
        date_obj = datetime.strptime(date_string, '%Y-%m-%d')
        return date_obj.strftime('%d.%m.%Y')
    except:
        return date_string


if __name__ == "__main__":
    # Tests
    test_files = [
        "01.11.2025.xlsx",
        "2025-11-01.xlsx",
        "01_11_2025.xlsx",
        "Dienstplan_01.11.2025.xlsx",
        "/path/to/01.11.2025.xlsx",
        "invalid.xlsx"
    ]
    
    for test_file in test_files:
        date = extract_date_from_filename(test_file)
        if date:
            german_date = format_date_german(date)
            print(f"✓ {test_file:40} → {date} → {german_date}")
        else:
            print(f"✗ {test_file:40} → Kein Datum erkannt")
