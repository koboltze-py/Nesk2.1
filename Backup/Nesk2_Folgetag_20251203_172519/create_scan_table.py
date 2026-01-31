#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sqlite3

# Erstelle scan_kacheln Tabelle
conn = sqlite3.connect('Database/nesk.db')
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS scan_kacheln (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        typ TEXT NOT NULL,
        email_adresse TEXT,
        standard_text TEXT,
        erstellt_am TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

conn.commit()
conn.close()

print("✓ Tabelle scan_kacheln erstellt!")
