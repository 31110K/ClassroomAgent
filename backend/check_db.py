"""Quick CLI utility to inspect assignments in the SQLite database."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import get_db_connection, init_db


def main() -> None:
    init_db()
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT assignment_id, course_name, title, deadline, status, priority, risk_score
            FROM assignments
            ORDER BY deadline IS NULL, deadline ASC
            """
        ).fetchall()
        for row in rows:
            print(dict(row))


if __name__ == "__main__":
    main()
