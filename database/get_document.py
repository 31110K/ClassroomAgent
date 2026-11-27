"""Retrieve uploaded document path for an assignment."""

from __future__ import annotations

from pathlib import Path

from database.db import get_db_connection, init_db


def get_document_path(
    assignment_id: str,
    db_path: str | Path | None = None,
) -> str | None:
    """Return the stored document path for an assignment, or None."""
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT document_path
            FROM assignment_documents
            WHERE assignment_id = ?
            """,
            (assignment_id,),
        ).fetchone()
        if row:
            return row["document_path"]
    return None
