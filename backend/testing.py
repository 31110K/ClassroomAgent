"""Quick CLI utility to inspect SQLite table schemas."""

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
        for table in [
            "assignments",
            "assignment_reports",
            "assignment_plans",
            "assignment_documents",
            "assignment_solutions",
            "sync_state",
            "schema_migrations",
        ]:
            print(f"\n--- {table} ---")
            rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
            for row in rows:
                print(tuple(row))


if __name__ == "__main__":
    main()
