import sqlite3

conn = sqlite3.connect('Database/Nesk2.db')
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print("Tabellen in der Datenbank:")
for t in tables:
    print(f"  - {t[0]}")

conn.close()
