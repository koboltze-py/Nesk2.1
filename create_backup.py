import shutil
import os
from datetime import datetime

# Source directory (current directory)
src = '.'

# Backup directory with shorter name
timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
backup_name = f'Nesk2_Folgetag_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
backup_dir = os.path.join('Backup', backup_name)

# Create backup
try:
    # Copy only important directories to avoid path length issues
    os.makedirs(backup_dir, exist_ok=True)
    
    important_dirs = ['Database', 'Function', 'Gui', 'Json', 'Main']
    
    for dir_name in important_dirs:
        src_path = os.path.join(src, dir_name)
        dst_path = os.path.join(backup_dir, dir_name)
        if os.path.exists(src_path):
            shutil.copytree(
                src_path,
                dst_path,
                ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo')
            )
            print(f"✅ {dir_name} kopiert")
    
    # Copy important root files
    root_files = [f for f in os.listdir(src) if f.endswith('.py') and f not in ['check_excel.py', 'create_backup.py']]
    for file in root_files:
        shutil.copy2(os.path.join(src, file), os.path.join(backup_dir, file))
        print(f"✅ {file} kopiert")
    
    print(f"\n✅ Backup erfolgreich erstellt: {backup_dir}")
except Exception as e:
    print(f"❌ Fehler beim Backup: {e}")
