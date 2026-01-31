#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Repariert Icons und fügt Scan-Button hinzu

with open('Gui/main_window.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Finde und ersetze die defekten Zeilen
for i in range(len(lines)):
    if 'Checklisten und AOCC' in lines[i]:
        lines[i] = '            ("  📄 Checklisten und AOCC", self.show_checklisten),\n'
    elif 'Archiv' in lines[i] and 'show_archiv' in lines[i] and i > 105 and i < 115:
        # Füge Scan-Button VOR Archiv ein
        lines[i] = '            ("  📧 Scan", self.show_scan),\n            ("  📦 Archiv", self.show_archiv),\n'

with open('Gui/main_window.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("✓ Icons repariert und Scan-Button hinzugefügt!")
