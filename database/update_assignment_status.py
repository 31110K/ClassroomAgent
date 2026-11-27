"""Update assignment status safely."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from database.db import VALID_STATUSES, get_db_connection, init_db


def update_assignment_status(
    assignment_id: str,
    status: str,
    db_path: str | Path | None = None,
) -> bool:
    """Update assignment status; returns True if a row was updated."""
    if status not in VALID_STATUSES:
        raise ValueError(
            f"Invalid status {status!r}. Must be one of {VALID_STATUSES}."
        )
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_db_connection(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE assignments
            SET status = ?, last_updated = ?
            WHERE assignment_id = ?
            """,
            (status, now, assignment_id),
        )
        return cur.rowcount > 0
