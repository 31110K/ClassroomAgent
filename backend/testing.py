import sqlite3

conn = sqlite3.connect("database/assignments.db")
cursor = conn.cursor()

for table in [
    "assignments",
    "assignment_reports",
    "assignment_plans"
]:
    print(f"\n--- {table} ---")
    rows = cursor.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    for row in rows:
        print(row)

conn.close()