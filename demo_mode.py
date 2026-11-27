"""Offline Demo Mode seeder using an isolated SQLite database."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from docx import Document

from config import DEMO_DB_PATH, PROJECT_ROOT
from database.db import get_db_connection, init_db, save_assignment_analysis
from database.save_document import save_document


def _create_sample_assignment_docx(target_path: Path) -> Path:
    """Create a sample assignment DOCX file for demonstrating the Solver."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.add_heading("CS-301: Data Structures & Algorithms — Assignment 3", level=1)
    doc.add_paragraph(
        "1. Explain the time and space complexity trade-offs between Merge Sort "
        "and Quick Sort in both average and worst-case scenarios."
    )
    doc.add_paragraph(
        "2. Write a Python function `has_cycle(graph)` using Depth-First Search "
        "to detect whether a directed graph represented as an adjacency list contains a cycle."
    )
    doc.save(str(target_path))
    return target_path


def seed_demo_database(db_path: Path | None = None, force: bool = False) -> Path:
    """Populate the isolated demo database with sample courses, assignments, reports, and plans."""
    target_db = db_path or DEMO_DB_PATH
    init_db(target_db)

    with get_db_connection(target_db) as conn:
        count = conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0]
        if count > 0 and not force:
            return target_db

    now = datetime.now(timezone.utc)
    sample_doc = _create_sample_assignment_docx(
        PROJECT_ROOT / "demo_data" / "sample_assignment.docx"
    )

    demo_assignments = [
        {
            "assignment_id": "demo_cs301_a3",
            "course_id": "demo_cs301",
            "course_name": "CS-301: Data Structures & Algorithms",
            "title": "Assignment 3: Graph Algorithms & Sorting Analysis",
            "description": (
                "Analyze sorting algorithm trade-offs and implement cycle detection "
                "in directed graphs using DFS."
            ),
            "deadline": (now + timedelta(days=2)).isoformat().replace("+00:00", "Z"),
            "classroom_link": "https://classroom.google.com/c/demo-cs301",
            "status": "planned",
            "priority": "high",
            "risk_score": 0.82,
            "src": "demo_seed",
        },
        {
            "assignment_id": "demo_cs410_p1",
            "course_id": "demo_cs410",
            "course_name": "CS-410: Machine Learning",
            "title": "Project 1: Regularized Linear & Logistic Regression",
            "description": (
                "Implement L2-regularized logistic regression from scratch with NumPy "
                "and evaluate ROC-AUC on a validation split."
            ),
            "deadline": (now + timedelta(days=6)).isoformat().replace("+00:00", "Z"),
            "classroom_link": "https://classroom.google.com/c/demo-cs410",
            "status": "in_progress",
            "priority": "medium",
            "risk_score": 0.58,
            "src": "demo_seed",
        },
        {
            "assignment_id": "demo_se204_lab2",
            "course_id": "demo_se204",
            "course_name": "SE-204: Software Engineering",
            "title": "Lab 2: Automated Testing & CI Pipeline",
            "description": (
                "Write unit and integration tests using pytest and configure "
                "automated test checks for a REST service."
            ),
            "deadline": (now + timedelta(days=10)).isoformat().replace("+00:00", "Z"),
            "classroom_link": "https://classroom.google.com/c/demo-se204",
            "status": "pending",
            "priority": "low",
            "risk_score": 0.25,
            "src": "demo_seed",
        },
        {
            "assignment_id": "demo_cs301_a2",
            "course_id": "demo_cs301",
            "course_name": "CS-301: Data Structures & Algorithms",
            "title": "Assignment 2: Balanced Binary Search Trees",
            "description": "Implement AVL tree rotations and verify height invariants.",
            "deadline": (now - timedelta(days=3)).isoformat().replace("+00:00", "Z"),
            "classroom_link": "https://classroom.google.com/c/demo-cs301",
            "status": "completed",
            "priority": "medium",
            "risk_score": 0.45,
            "src": "demo_seed",
        },
    ]

    now_iso = now.isoformat()
    with get_db_connection(target_db) as conn:
        for item in demo_assignments:
            conn.execute(
                """
                INSERT OR IGNORE INTO assignments (
                    assignment_id, course_id, course_name, title, description,
                    deadline, classroom_link, status, priority, risk_score,
                    src, external_id, first_seen, last_updated, last_synced_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["assignment_id"],
                    item["course_id"],
                    item["course_name"],
                    item["title"],
                    item["description"],
                    item["deadline"],
                    item["classroom_link"],
                    item["status"],
                    item["priority"],
                    item["risk_score"],
                    item["src"],
                    f"demo:{item['assignment_id']}",
                    now_iso,
                    now_iso,
                    now_iso,
                ),
            )

    save_assignment_analysis(
        "demo_cs301_a3",
        risk_score=0.82,
        priority="high",
        report={
            "topics": [
                "Divide-and-Conquer Sorting (Merge Sort vs Quick Sort)",
                "Directed Graph Cycle Detection via 3-Color DFS",
                "Asymptotic Time and Space Complexity",
            ],
            "resources": [
                {
                    "title": "MIT OpenCourseWare: Introduction to Algorithms",
                    "source_name": "MIT OCW",
                    "url": "https://ocw.mit.edu",
                    "why_useful": "Covers sorting recurrences and DFS graph classification.",
                },
                {
                    "title": "Python Standard Library Documentation",
                    "source_name": "Python Docs",
                    "url": "https://docs.python.org/3/",
                    "why_useful": "Reference for collections and recursion limits in Python.",
                },
            ],
            "implementation_steps": [
                "Compare Merge Sort and Quick Sort recurrences and memory footprints.",
                "Model the directed graph as an adjacency list dictionary.",
                "Implement 3-state DFS (unvisited, visiting, visited) to detect back-edges.",
                "Write unit tests covering cyclic, acyclic, and disconnected graphs.",
            ],
        },
        plan={
            "tasks": [
                {
                    "title": "Review Merge Sort & Quick Sort Complexity",
                    "description": "Summarize best, average, and worst-case bounds.",
                    "estimated_minutes": 45,
                    "priority": "high",
                    "category": "learning",
                },
                {
                    "title": "Implement 3-Color DFS Cycle Detector",
                    "description": "Write has_cycle(graph) with edge-case handling.",
                    "estimated_minutes": 60,
                    "priority": "high",
                    "category": "implementation",
                },
                {
                    "title": "Test Graph Edge Cases",
                    "description": "Test self-loops, disconnected components, and DAGs.",
                    "estimated_minutes": 30,
                    "priority": "medium",
                    "category": "testing",
                },
            ]
        },
        status="planned",
        db_path=target_db,
    )

    save_document(
        "demo_cs301_a3",
        str(sample_doc),
        original_filename=sample_doc.name,
        db_path=target_db,
    )

    return target_db


if __name__ == "__main__":
    path = seed_demo_database(force=True)
    print(f"Demo database seeded at: {path}")
