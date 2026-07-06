import sqlite3

conn = sqlite3.connect("database/assignments.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS assignments(
    assignment_id TEXT PRIMARY KEY,
    course_name TEXT,
    title TEXT,
    description TEXT,
    deadline TEXT,
    classroom_link TEXT,
    first_seen TEXT,
    last_updated TEXT
)
""")

conn.commit()