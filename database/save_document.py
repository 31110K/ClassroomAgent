"""Save uploaded assignment document metadata into SQLite."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from database.db import get_db_connection, init_db


def save_document(
    assignment_id: str,
    document_path: str,
    original_filename: str | None = None,
    db_path: str | Path | None = None,
) -> None:
    """Persist document association in assignment_documents and assignments."""
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    filename = original_filename or Path(document_path).name

    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO assignment_documents (
                assignment_id, document_path, original_filename, uploaded_at
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(assignment_id) DO UPDATE SET
                document_path = excluded.document_path,
                original_filename = excluded.original_filename,
                uploaded_at = excluded.uploaded_at
            """,
            (assignment_id, str(document_path), filename, now),
        )
        conn.execute(
            """
            UPDATE assignments
            SET document_path = ?,
                document_uploaded = 1,
                last_updated = ?
            WHERE assignment_id = ?
            """,
            (str(document_path), now, assignment_id),
        )
