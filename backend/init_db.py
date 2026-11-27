"""Safe database initialization script (never deletes existing data)."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import init_db


def main() -> None:
    db_path = init_db()
    print(f"Database initialized safely at: {db_path}")


if __name__ == "__main__":
    main()
