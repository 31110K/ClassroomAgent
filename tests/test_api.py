"""Tests for FastAPI backend endpoints."""

from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from fastapi.testclient import TestClient

from backend.agents.assignment_sync import save_assignment
from backend.api.app import create_app
from database.db import init_db, save_assignment_analysis


def _seed_one_assignment(db_path: Path) -> None:
    init_db(db_path)
    save_assignment(
        {
            "assignment_id": "api_a1",
            "course_id": "c_101",
            "course_name": "CS-101",
            "title": "API Test Assignment",
            "description": "Test description",
            "deadline": "2026-12-20T23:59:00Z",
            "classroom_link": "https://classroom.google.com/c/1/a/1",
            "status": "pending",
            "src": "google_classroom",
        },
        db_path=db_path,
    )
    save_assignment_analysis(
        "api_a1",
        risk_score=0.78,
        priority="high",
        report={
            "topics": ["REST APIs"],
            "resources": [
                {
                    "title": "FastAPI Docs",
                    "url": "https://fastapi.tiangolo.com",
                    "source_name": "FastAPI",
                    "why_useful": "Official documentation",
                }
            ],
            "implementation_steps": ["Define schemas", "Add routes"],
        },
        plan={
            "tasks": [
                {
                    "title": "Read FastAPI docs",
                    "description": "Review routing",
                    "estimated_minutes": 30,
                    "priority": "high",
                    "category": "learning",
                }
            ]
        },
        status="planned",
        db_path=db_path,
    )


def test_dashboard_assignments_courses_reports_and_task_toggle(temp_db: Path) -> None:
    _seed_one_assignment(temp_db)
    client = TestClient(create_app())

    assert client.get("/api/health").json() == {"status": "ok"}

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    assert dash.json()["stats"]["total"] == 1
    assert dash.json()["stats"]["high_risk"] == 1

    items = client.get("/api/assignments", params={"search": "API Test"}).json()
    assert len(items) == 1
    assert items[0]["assignment_id"] == "api_a1"

    detail = client.get("/api/assignments/api_a1").json()
    assert detail["plan"]["tasks"][0]["completed"] is False

    toggled = client.patch(
        "/api/assignments/api_a1/plan/tasks/0", json={"completed": True}
    )
    assert toggled.status_code == 200
    assert toggled.json()["plan"]["tasks"][0]["completed"] is True

    status_res = client.patch(
        "/api/assignments/api_a1/status", json={"status": "in_progress"}
    )
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "in_progress"

    courses = client.get("/api/courses").json()
    assert len(courses) == 1
    assert courses[0]["course_name"] == "CS-101"

    reports = client.get("/api/reports").json()
    assert len(reports) == 1
    assert reports[0]["assignment_id"] == "api_a1"

    settings = client.get("/api/settings").json()
    assert "gemini_configured" in settings


def test_solver_upload_and_job_status(temp_db: Path, tmp_path: Path, monkeypatch) -> None:
    _seed_one_assignment(temp_db)
    monkeypatch.setattr("backend.api.routes.submit_solver_job", lambda **kwargs: None)
    import config

    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path / "uploads")

    doc = Document()
    doc.add_paragraph("1. Explain FastAPI.")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    client = TestClient(create_app())
    res = client.post(
        "/api/solver/upload",
        data={"assignment_id": "api_a1"},
        files={"file": ("hw.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert res.status_code == 200
    job = res.json()
    assert job["status"] == "queued"

    job_res = client.get(f"/api/solver/jobs/{job['job_id']}")
    assert job_res.status_code == 200
    assert job_res.json()["filename"] == "hw.docx"
