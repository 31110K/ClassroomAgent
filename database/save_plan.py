import sqlite3
import json
from datetime import datetime


def save_plan(
    assignment_id,
    plan
):

    conn = sqlite3.connect(
        "database/assignments.db"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_plans(

            plan_id INTEGER PRIMARY KEY AUTOINCREMENT,

            assignment_id TEXT,

            plan_json TEXT,

            created_at TEXT
        )
        """
    )

    cursor.execute(
        """
        INSERT INTO assignment_plans(

            assignment_id,
            plan_json,
            created_at

        )
        VALUES (?, ?, ?)
        """,
        (
            assignment_id,
            json.dumps(plan),
            datetime.now().isoformat()
        )
    )

    conn.commit()
    conn.close()