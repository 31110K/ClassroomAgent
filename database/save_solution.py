import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "assignments.db"


def save_solution(
    assignment_id: str,
    solution_path: str
):

    conn = sqlite3.connect(str(DB_PATH))

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_solutions(
            assignment_id TEXT PRIMARY KEY,
            solution_docx_path TEXT,
            generated_at TEXT,
            status TEXT
        )
        """
    )

    conn.execute(
        """
        INSERT OR REPLACE INTO
        assignment_solutions(
            assignment_id,
            solution_docx_path,
            generated_at,
            status
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            assignment_id,
            solution_path,
            datetime.now().isoformat(),
            "generated"
        )
    )

    conn.commit()
    conn.close()
