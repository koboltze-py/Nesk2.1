import sqlite3

conn = sqlite3.connect('Database/nesk.db')
cursor = conn.cursor()

# Alle Ereignisse abrufen
cursor.execute('SELECT id, titel, erstellt_am FROM ereignisse ORDER BY id')
ereignisse = cursor.fetchall()

print('=== Ereignisse in Datenbank ===')
for e in ereignisse:
    print(f'ID {e[0]}: {e[1]} ({e[2]})')

print(f'\nGesamt: {len(ereignisse)} Ereignisse')

# Duplikate prüfen
cursor.execute('SELECT titel, COUNT(*) as count FROM ereignisse GROUP BY titel HAVING count > 1')
duplikate = cursor.fetchall()

if duplikate:
    print('\n=== DUPLIKATE gefunden ===')
    for titel, count in duplikate:
        print(f'"{titel}" existiert {count}x')
else:
    print('\n✓ Keine Duplikate in DB gefunden')

conn.close()
