"""Centralized SQLite database connection, initialization, and migrations."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import sqlite3
from typing import Any, Iterator

from config import get_active_db_path

logger = logging.getLogger(__name__)

VALID_STATUSES = ("pending", "planned", "in_progress", "completed")
VALID_PRIORITIES = ("low", "medium", "high")

# Expected columns on `assignments` table for safe additive migrations.
_ASSIGNMENT_MIGRATION_COLUMNS: dict[str, str] = {
    "course_id": "TEXT",
    "external_id": "TEXT",
    "document_path": "TEXT",
    "document_uploaded": "INTEGER NOT NULL DEFAULT 0",
    "last_synced_at": "TEXT",
}


class DatabaseError(RuntimeError):
    """Raised when a database operation fails safely."""


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Resolve target database path and ensure its parent directory exists."""
    path = Path(db_path) if db_path is not None else get_active_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a configured SQLite connection with foreign keys enabled."""
    resolved = resolve_db_path(db_path)
    try:
        conn = sqlite3.connect(str(resolved), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            conn.execute("PRAGMA journal_mode = WAL;")
        except sqlite3.OperationalError:
            # Ignore if WAL is unsupported on a specific filesystem/mode
            pass
        return conn
    except sqlite3.Error as exc:
        logger.exception("Failed to connect to SQLite database at %s", resolved)
        raise DatabaseError(f"Failed to connect to database at {resolved}: {exc}") from exc


@contextmanager
def get_db_connection(
    db_path: str | Path | None = None,
) -> Iterator[sqlite3.Connection]:
    """Context manager providing a transactional SQLite connection."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()


def _create_base_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignments (
            assignment_id TEXT PRIMARY KEY,
            course_id TEXT,
            course_name TEXT,
            title TEXT NOT NULL,
            description TEXT,
            deadline TEXT,
            classroom_link TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            priority TEXT,
            risk_score REAL,
            src TEXT,
            external_id TEXT,
            first_seen TEXT,
            last_updated TEXT,
            document_path TEXT,
            document_uploaded INTEGER NOT NULL DEFAULT 0,
            last_synced_at TEXT
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_reports (
            report_id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id TEXT NOT NULL,
            report_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (assignment_id)
                REFERENCES assignments(assignment_id)
                ON DELETE CASCADE
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_plans (
            plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id TEXT NOT NULL,
            plan_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (assignment_id)
                REFERENCES assignments(assignment_id)
                ON DELETE CASCADE
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_documents (
            assignment_id TEXT PRIMARY KEY,
            document_path TEXT NOT NULL,
            original_filename TEXT,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY (assignment_id)
                REFERENCES assignments(assignment_id)
                ON DELETE CASCADE
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_solutions (
            assignment_id TEXT PRIMARY KEY,
            solution_docx_path TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'generated',
            FOREIGN KEY (assignment_id)
                REFERENCES assignments(assignment_id)
                ON DELETE CASCADE
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sync_state (
            sync_key TEXT PRIMARY KEY,
            last_sync_at TEXT,
            metadata_json TEXT
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL,
            description TEXT NOT NULL
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS solver_jobs (
            job_id TEXT PRIMARY KEY,
            assignment_id TEXT,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'queued',
            stage TEXT NOT NULL DEFAULT 'uploading',
            progress INTEGER NOT NULL DEFAULT 0,
            questions_json TEXT,
            answers_json TEXT,
            output_file TEXT,
            error TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (assignment_id)
                REFERENCES assignments(assignment_id)
                ON DELETE SET NULL
        )
        """
    )


def _run_migrations(conn: sqlite3.Connection) -> None:
    """Apply safe, idempotent schema migrations without deleting user data."""
    existing_cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(assignments)").fetchall()
    }
    for col_name, col_def in _ASSIGNMENT_MIGRATION_COLUMNS.items():
        if col_name not in existing_cols:
            conn.execute(
                f"ALTER TABLE assignments ADD COLUMN {col_name} {col_def}"
            )

    # Ensure assignment_documents has original_filename if created by legacy code
    doc_cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(assignment_documents)").fetchall()
    }
    if "original_filename" not in doc_cols:
        conn.execute(
            "ALTER TABLE assignment_documents ADD COLUMN original_filename TEXT"
        )

    # Normalize null/empty status to 'pending'
    conn.execute(
        """
        UPDATE assignments
        SET status = 'pending'
        WHERE status IS NULL OR TRIM(status) = ''
        """
    )

    # Record baseline migration version 1 if not present
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT OR IGNORE INTO schema_migrations (version, applied_at, description)
        VALUES (?, ?, ?)
        """,
        (1, now, "Initial schema with indexes, foreign keys, and additive columns"),
    )


def _create_indexes(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_assignments_course_name ON assignments(course_name)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_assignments_status ON assignments(status)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_assignments_deadline ON assignments(deadline)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_assignments_external_id ON assignments(external_id)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_reports_assignment_created ON assignment_reports(assignment_id, created_at)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_plans_assignment_created ON assignment_plans(assignment_id, created_at)"
    )


def init_db(db_path: str | Path | None = None) -> Path:
    """Initialize database tables, migrations, and indexes safely (never deletes data)."""
    resolved = resolve_db_path(db_path)
    with get_db_connection(resolved) as conn:
        _create_base_tables(conn)
        _run_migrations(conn)
        _create_indexes(conn)
    return resolved


def save_assignment_analysis(
    assignment_id: str,
    *,
    risk_score: float | None = None,
    priority: str | None = None,
    report: dict[str, Any] | None = None,
    plan: dict[str, Any] | None = None,
    status: str = "planned",
    db_path: str | Path | None = None,
) -> None:
    """Atomically save report, plan, risk assessment, and status in one transaction."""
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {status!r}")

    now = datetime.now(timezone.utc).isoformat()
    init_db(db_path)

    with get_db_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT assignment_id, status FROM assignments WHERE assignment_id = ?",
            (assignment_id,),
        ).fetchone()
        if existing is None:
            raise DatabaseError(
                f"Cannot save analysis: assignment {assignment_id!r} does not exist."
            )

        if report is not None:
            conn.execute(
                """
                INSERT INTO assignment_reports (assignment_id, report_json, created_at)
                VALUES (?, ?, ?)
                """,
                (assignment_id, json.dumps(report), now),
            )

        if plan is not None:
            conn.execute(
                """
                INSERT INTO assignment_plans (assignment_id, plan_json, created_at)
                VALUES (?, ?, ?)
                """,
                (assignment_id, json.dumps(plan), now),
            )

        # Preserve user-advanced statuses ('in_progress', 'completed')
        current_status = existing["status"]
        next_status = current_status if current_status in ("in_progress", "completed") else status

        conn.execute(
            """
            UPDATE assignments
            SET risk_score = COALESCE(?, risk_score),
                priority = COALESCE(?, priority),
                status = ?,
                last_updated = ?
            WHERE assignment_id = ?
            """,
            (risk_score, priority, next_status, now, assignment_id),
        )
