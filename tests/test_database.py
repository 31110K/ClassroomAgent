"""Tests for SQLite initialization, migrations, persistence, and sync deduplication."""

from __future__ import annotations

from pathlib import Path
import sqlite3

from backend.agents.assignment_sync import save_assignment
from database.db import (
    get_db_connection,
    init_db,
    save_assignment_analysis,
)
from database.get_document import get_document_path
from database.get_solution import get_solution_path
from database.save_document import save_document
from database.save_solution import save_solution
from database.update_assignment_status import update_assignment_status


def test_init_db_never_deletes_existing_data(temp_db: Path) -> None:
    init_db(temp_db)
    with get_db_connection(temp_db) as conn:
        conn.execute(
            """
            INSERT INTO assignments (assignment_id, course_name, title, status)
            VALUES ('a1', 'CS101', 'Keep Me', 'in_progress')
            """
        )

    # Re-running init_db must preserve existing records
    init_db(temp_db)
    with get_db_connection(temp_db) as conn:
        row = conn.execute(
            "SELECT title, status FROM assignments WHERE assignment_id = 'a1'"
        ).fetchone()
        assert row is not None
        assert row["title"] == "Keep Me"
        assert row["status"] == "in_progress"


def test_safe_migration_on_legacy_schema(tmp_path: Path) -> None:
    legacy_db = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(legacy_db))
    conn.execute(
        """
        CREATE TABLE assignments (
            assignment_id TEXT PRIMARY KEY,
            course_name TEXT,
            title TEXT,
            description TEXT,
            deadline TEXT,
            classroom_link TEXT,
            status TEXT,
            priority INTEGER,
            risk_score REAL,
            src TEXT,
            first_seen TEXT,
            last_updated TEXT
        )
        """
    )
    conn.execute(
        """
        INSERT INTO assignments (assignment_id, course_name, title, status)
        VALUES ('legacy_1', 'Math 101', 'Legacy HW', 'completed')
        """
    )
    conn.commit()
    conn.close()

    init_db(legacy_db)

    with get_db_connection(legacy_db) as conn:
        cols = {
            r["name"]
            for r in conn.execute("PRAGMA table_info(assignments)").fetchall()
        }
        assert {"course_id", "external_id", "document_path", "document_uploaded", "last_synced_at"}.issubset(cols)
        row = conn.execute(
            "SELECT title, status FROM assignments WHERE assignment_id = 'legacy_1'"
        ).fetchone()
        assert row["title"] == "Legacy HW"
        assert row["status"] == "completed"


def test_save_assignment_preserves_status_and_risk_on_resync(temp_db: Path) -> None:
    init_db(temp_db)
    base = {
        "assignment_id": "hw1",
        "external_id": "classroom:c1:w1",
        "course_id": "c1",
        "course_name": "Algorithms",
        "title": "HW 1",
        "description": "Original description",
        "deadline": "2026-12-01T23:59:00Z",
        "classroom_link": "https://classroom.google.com/c/1/a/1",
        "status": "pending",
        "priority": None,
        "risk_score": None,
        "src": "google_classroom",
    }
    assert save_assignment(base, db_path=temp_db) == "inserted"

    # Simulate user & agent updates
    update_assignment_status("hw1", "in_progress", db_path=temp_db)
    save_assignment_analysis(
        "hw1",
        risk_score=0.85,
        priority="high",
        report={"topics": ["DP"], "resources": [], "implementation_steps": ["Solve"]},
        plan={"tasks": [{"title": "Study DP", "description": "Read", "estimated_minutes": 30, "priority": "high", "category": "learning"}]},
        status="planned",
        db_path=temp_db,
    )

    # Re-sync with updated description
    updated = dict(base)
    updated["description"] = "Updated description from Classroom"
    updated["status"] = "pending"
    assert save_assignment(updated, db_path=temp_db) == "updated"

    with get_db_connection(temp_db) as conn:
        row = conn.execute("SELECT * FROM assignments WHERE assignment_id = 'hw1'").fetchone()
        assert row["description"] == "Updated description from Classroom"
        assert row["status"] == "in_progress"
        assert row["risk_score"] == 0.85
        assert row["priority"] == "high"


def test_duplicate_sync_returns_unchanged(temp_db: Path) -> None:
    init_db(temp_db)
    item = {
        "assignment_id": "hw2",
        "external_id": "classroom:c1:w2",
        "course_id": "c1",
        "course_name": "OS",
        "title": "Lab 1",
        "description": "Threads",
        "deadline": "",
        "classroom_link": "https://classroom.google.com/c/1/a/2",
        "status": "pending",
        "src": "google_classroom",
    }
    assert save_assignment(item, db_path=temp_db) == "inserted"
    assert save_assignment(item, db_path=temp_db) == "unchanged"

    with get_db_connection(temp_db) as conn:
        count = conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0]
        assert count == 1


def test_document_and_solution_persistence(temp_db: Path) -> None:
    init_db(temp_db)
    save_assignment(
        {
            "assignment_id": "hw3",
            "course_name": "DB",
            "title": "SQL Lab",
            "description": "",
            "deadline": "",
            "classroom_link": "",
            "status": "pending",
            "src": "google_classroom",
        },
        db_path=temp_db,
    )
    save_document("hw3", "/tmp/hw3.pdf", original_filename="hw3.pdf", db_path=temp_db)
    save_solution("hw3", "/tmp/hw3_solution.docx", db_path=temp_db)

    assert get_document_path("hw3", db_path=temp_db) == "/tmp/hw3.pdf"
    assert get_solution_path("hw3", db_path=temp_db) == "/tmp/hw3_solution.docx"
