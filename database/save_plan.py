"""Save execution plan JSON for an assignment."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from database.db import get_db_connection, init_db


def save_plan(
    assignment_id: str,
    plan: dict[str, Any],
    db_path: str | Path | None = None,
) -> None:
    """Insert an execution plan record for an assignment."""
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO assignment_plans (assignment_id, plan_json, created_at)
            VALUES (?, ?, ?)
            """,
            (assignment_id, json.dumps(plan), now),
        )
