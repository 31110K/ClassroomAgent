"""Save generated DOCX solution metadata into SQLite."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from database.db import get_db_connection, init_db


def save_solution(
    assignment_id: str,
    solution_path: str,
    status: str = "generated",
    db_path: str | Path | None = None,
) -> None:
    """Persist generated solution path for an assignment."""
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO assignment_solutions (
                assignment_id, solution_docx_path, generated_at, status
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(assignment_id) DO UPDATE SET
                solution_docx_path = excluded.solution_docx_path,
                generated_at = excluded.generated_at,
                status = excluded.status
            """,
            (assignment_id, str(solution_path), now, status),
        )
