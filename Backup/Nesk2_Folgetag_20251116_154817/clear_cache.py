"""
Löscht alle Cache-Dateien und temporäre Dateien
"""
import os
import shutil
from pathlib import Path

def clear_cache():
    cache_dirs = [
        '__pycache__',
        '.pytest_cache',
        'build',
        'dist',
        '*.pyc',
        '*.pyo',
        '*.egg-info'
    ]
    
    removed = []
    
    # Root-Verzeichnis
    root = Path('.')
    
    # __pycache__ Ordner finden und löschen
    for pycache in root.rglob('__pycache__'):
        try:
            shutil.rmtree(pycache)
            removed.append(str(pycache))
            print(f'✓ Gelöscht: {pycache}')
        except Exception as e:
            print(f'✗ Fehler bei {pycache}: {e}')
    
    # .pyc Dateien finden und löschen
    for pyc in root.rglob('*.pyc'):
        try:
            pyc.unlink()
            removed.append(str(pyc))
            print(f'✓ Gelöscht: {pyc}')
        except Exception as e:
            print(f'✗ Fehler bei {pyc}: {e}')
    
    # .pyo Dateien finden und löschen
    for pyo in root.rglob('*.pyo'):
        try:
            pyo.unlink()
            removed.append(str(pyo))
            print(f'✓ Gelöscht: {pyo}')
        except Exception as e:
            print(f'✗ Fehler bei {pyo}: {e}')
    
    print(f'\n✓ {len(removed)} Cache-Einträge gelöscht')
    print('\nBitte App neu starten!')

if __name__ == '__main__':
    print('=== Cache löschen ===\n')
    clear_cache()
