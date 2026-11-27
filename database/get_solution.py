"""Retrieve generated solution DOCX path for an assignment."""

from __future__ import annotations

from pathlib import Path

from database.db import get_db_connection, init_db


def get_solution_path(
    assignment_id: str,
    db_path: str | Path | None = None,
) -> str | None:
    """Return the stored solution DOCX path for an assignment, or None."""
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT solution_docx_path
            FROM assignment_solutions
            WHERE assignment_id = ?
            """,
            (assignment_id,),
        ).fetchone()
        if row:
            return row["solution_docx_path"]
    return None
