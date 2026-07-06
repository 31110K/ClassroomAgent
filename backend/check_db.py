import sqlite3

conn = sqlite3.connect(
    "database/assignments.db"
)

cursor = conn.cursor()

rows = cursor.execute(
    """
    SELECT
    course_name,
    title,
    deadline
    FROM assignments
    """
).fetchall()

for row in rows:

    print(row)

conn.close()