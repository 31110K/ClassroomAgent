import sqlite3
import os

DB_PATH = "database/assignments.db"

if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
    print("Old database removed")

conn = sqlite3.connect(DB_PATH)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE assignments(

    assignment_id TEXT PRIMARY KEY,

    course_name TEXT,

    title TEXT,

    description TEXT,

    deadline TEXT,

    classroom_link TEXT,

    status TEXT,

    priority INTEGER,

    risk_score REAL,

    src TEXT,

    first_seen TEXT,

    last_updated TEXT
)
""")

conn.commit()
conn.close()