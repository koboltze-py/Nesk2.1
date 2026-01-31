from Database.db_handler import DatabaseHandler

db = DatabaseHandler()
conn = db._get_connection()
cursor = conn.cursor()
cursor.execute("DELETE FROM teamplanung_snapshots")
conn.commit()
conn.close()
print("✅ Alle Test-Snapshots gelöscht")
