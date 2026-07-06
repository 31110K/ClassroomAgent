import sqlite3
import json
from datetime import datetime


def save_report(
    assignment_id,
    report
):

    conn = sqlite3.connect(
        "database/assignments.db"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_reports(

            report_id INTEGER PRIMARY KEY AUTOINCREMENT,

            assignment_id TEXT,

            report_json TEXT,

            created_at TEXT
        )
        """
    )

    cursor.execute(
        """
        INSERT INTO assignment_reports(

            assignment_id,
            report_json,
            created_at

        )
        VALUES (?, ?, ?)
        """,
        (
            assignment_id,
            json.dumps(report),
            datetime.now().isoformat()
        )
    )

    conn.commit()
    conn.close()