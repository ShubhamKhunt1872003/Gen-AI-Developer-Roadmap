import sqlite3
conn = sqlite3.connect("practice.db")

conn.execute("""
    CREATE TABLE IF NOT EXISTS user(id INTEGER PRIMARY KEY, name TEXT NOT NULL, location TEXT)
""")

conn.commit() 

conn.execute("""
    INSERT INTO user (name, location) VALUES(?, ?)
""", ('Govind', 'Surat'))

conn.commit()

response = conn.execute("""
    SELECT id, name, location FROM user WHERE location = ?
""", ("Surat",)).fetchall()

print(response)

conn.close()