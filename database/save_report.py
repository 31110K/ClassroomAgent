"""Save research report JSON for an assignment."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from database.db import get_db_connection, init_db


def save_report(
    assignment_id: str,
    report: dict[str, Any],
    db_path: str | Path | None = None,
) -> None:
    """Insert a research report record for an assignment."""
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO assignment_reports (assignment_id, report_json, created_at)
            VALUES (?, ?, ?)
            """,
            (assignment_id, json.dumps(report), now),
        )
