"""Tests for LangGraph agents, validation, and atomic execution persistence."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock

from backend.agents.assignment_sync import save_assignment
from backend.agents.graph import academic_graph
from backend.agents.planner_agent import normalize_plan_tasks
from backend.agents.research_agent import is_valid_http_url, normalize_research_report
from backend.agents.risk_agent import compute_days_remaining, validate_risk_output
from backend.models.schema import Evaluator, PlannerOutput, PlannerTask, ResearchOutput, Resource
from database.db import get_db_connection, init_db


def test_risk_score_validation_and_past_deadline() -> None:
    score, prio = validate_risk_output(0.2, days_left=-2)
    assert score >= 0.9
    assert prio == "high"

    # 0-10 accidental scale gets normalized
    score2, prio2 = validate_risk_output(8.0, days_left=20)
    assert score2 == 0.8
    assert prio2 == "high"

    # Missing deadline
    assert compute_days_remaining("") is None
    future = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat().replace("+00:00", "Z")
    assert compute_days_remaining(future) in (4, 5)


def test_research_url_validation_and_normalization() -> None:
    assert is_valid_http_url("https://docs.python.org/3/")
    assert not is_valid_http_url("not-a-url")
    assert not is_valid_http_url("ftp://example.com/file")

    raw = ResearchOutput(
        topics=["Graphs", "  "],
        resources=[
            Resource(
                title="Python Docs",
                url="https://docs.python.org/3/",
                source_name="Python",
                why_useful="Official reference",
            ),
            Resource(
                title="Bad Link Ref",
                url="javascript:alert(1)",
                source_name="Unknown",
                why_useful="Should strip invalid URL",
            ),
        ],
        implementation_steps=["Step 1"],
    )
    normalized = normalize_research_report(raw)
    assert normalized["topics"] == ["Graphs"]
    assert normalized["resources"][0]["url"] == "https://docs.python.org/3/"
    assert normalized["resources"][1]["url"] == ""


def test_planner_deduplication_and_clamping() -> None:
    raw = PlannerOutput(
        tasks=[
            PlannerTask(
                title="Study Graphs",
                description="Read chapter 22",
                estimated_minutes=45,
                priority="high",
                category="learning",
            ),
            PlannerTask(
                title="Study Graphs",
                description="Duplicate task",
                estimated_minutes=30,
                priority="low",
                category="learning",
            ),
        ]
    )
    plan = normalize_plan_tasks(raw)
    assert len(plan["tasks"]) == 1
    assert plan["tasks"][0]["estimated_minutes"] == 45


def test_academic_graph_end_to_end_with_mocked_llm(temp_db: Path, monkeypatch) -> None:
    init_db(temp_db)
    save_assignment(
        {
            "assignment_id": "a_graph_1",
            "course_name": "CS101",
            "title": "Binary Trees",
            "description": "Implement BST",
            "deadline": "2026-12-10T23:59:00Z",
            "classroom_link": "",
            "status": "pending",
            "src": "google_classroom",
        },
        db_path=temp_db,
    )

    mock_llm = MagicMock()

    def _with_structured(schema):
        runner = MagicMock()
        if schema is Evaluator:
            runner.invoke.return_value = Evaluator(risk_score=0.6, priority="medium")
        elif schema is ResearchOutput:
            runner.invoke.return_value = ResearchOutput(
                topics=["Binary Search Trees"],
                resources=[
                    Resource(
                        title="MIT OCW",
                        url="https://ocw.mit.edu",
                        source_name="MIT",
                        why_useful="Lecture notes",
                    )
                ],
                implementation_steps=["Implement insert and search"],
            )
        elif schema is PlannerOutput:
            runner.invoke.return_value = PlannerOutput(
                tasks=[
                    PlannerTask(
                        title="Implement BST insert",
                        description="Write recursive insert",
                        estimated_minutes=45,
                        priority="medium",
                        category="implementation",
                    )
                ]
            )
        return runner

    mock_llm.with_structured_output.side_effect = _with_structured

    monkeypatch.setattr("backend.agents.risk_agent.get_llm", lambda: mock_llm)
    monkeypatch.setattr("backend.agents.research_agent.get_llm", lambda: mock_llm)
    monkeypatch.setattr("backend.agents.planner_agent.get_llm", lambda: mock_llm)

    result = academic_graph.invoke(
        {
            "assignment": {
                "assignment_id": "a_graph_1",
                "course_name": "CS101",
                "title": "Binary Trees",
                "description": "Implement BST",
                "deadline": "2026-12-10T23:59:00Z",
            },
            "db_path": str(temp_db),
            "saved": False,
            "error": None,
        }
    )

    assert result["saved"] is True
    with get_db_connection(temp_db) as conn:
        row = conn.execute(
            "SELECT status, risk_score, priority FROM assignments WHERE assignment_id = 'a_graph_1'"
        ).fetchone()
        assert row["status"] == "planned"
        assert row["priority"] == "medium"
        assert conn.execute("SELECT COUNT(*) FROM assignment_reports").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM assignment_plans").fetchone()[0] == 1
