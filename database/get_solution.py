import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "assignments.db"


def get_solution_path(
    assignment_id: str
):

    conn = sqlite3.connect(str(DB_PATH))

    row = conn.execute(
        """
        SELECT solution_docx_path
        FROM assignment_solutions
        WHERE assignment_id = ?
        """,
        (assignment_id,)
    ).fetchone()

    conn.close()

    if row:
        return row[0]

    return None