#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
sys.path.append('.')

from Database.db_handler import DatabaseHandler

# Initialisiere DB
db = DatabaseHandler()

# Füge Test-Scan-Kachel für Checklisten hinzu
kachel_id = db.add_scan_kachel(
    name="Checklisten an Burghammer",
    typ="email",
    email_adresse="burghammer@drk.de",
    standard_text="Hallo Herr Burghammer,\n\nanbei die Checklisten.\n\n\nMit freundlichen Grüßen"
)

print(f"✓ Test-Kachel erstellt (ID: {kachel_id})")

# Alle Kacheln anzeigen
kacheln = db.get_all_scan_kacheln()
print(f"\n✓ Gesamt {len(kacheln)} Scan-Kacheln in DB:")
for k in kacheln:
    print(f"  - {k['name']} ({k['typ']})")
