"""SQLite repository layer for ClassroomAgent FastAPI backend."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from database.db import get_db_connection, init_db
from database.update_assignment_status import update_assignment_status


def _is_overdue(deadline: str | None, status: str | None) -> bool:
    if not deadline or status == "completed":
        return False
    raw = str(deadline).strip()
    if not raw:
        return False
    try:
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt < datetime.now(timezone.utc)
    except ValueError:
        return False


def _row_to_summary(row: Any) -> dict[str, Any]:
    d = dict(row)
    return {
        "assignment_id": d["assignment_id"],
        "course_id": d.get("course_id") or "",
        "course_name": d.get("course_name") or "Unknown Course",
        "title": d.get("title") or "Untitled Assignment",
        "description": d.get("description") or "",
        "deadline": d.get("deadline") or "",
        "classroom_link": d.get("classroom_link") or "",
        "status": d.get("status") or "pending",
        "priority": str(d["priority"]).lower() if d.get("priority") else None,
        "risk_score": d.get("risk_score"),
        "src": d.get("src") or "",
        "first_seen": d.get("first_seen") or "",
        "last_updated": d.get("last_updated") or "",
        "document_uploaded": bool(d.get("document_uploaded")),
        "has_report": bool(d.get("has_report")),
        "has_plan": bool(d.get("has_plan")),
        "has_solution": bool(d.get("has_solution")),
        "is_overdue": _is_overdue(d.get("deadline"), d.get("status")),
    }


def list_assignments(
    *,
    search: str | None = None,
    course: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    sort_by: str = "deadline",
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []

    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append("(a.title LIKE ? OR a.description LIKE ? OR a.course_name LIKE ?)")
        params.extend([like, like, like])
    if course and course.strip():
        clauses.append("a.course_name = ?")
        params.append(course.strip())
    if status and status.strip():
        clauses.append("a.status = ?")
        params.append(status.strip())
    if priority and priority.strip():
        clauses.append("LOWER(a.priority) = ?")
        params.append(priority.strip().lower())

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    order_sql = {
        "deadline": "ORDER BY (a.deadline IS NULL OR a.deadline = ''), a.deadline ASC",
        "risk": "ORDER BY (a.risk_score IS NULL), a.risk_score DESC",
        "recent": "ORDER BY a.first_seen DESC",
    }.get(sort_by, "ORDER BY (a.deadline IS NULL OR a.deadline = ''), a.deadline ASC")

    query = f"""
        SELECT a.*,
            EXISTS(SELECT 1 FROM assignment_reports r WHERE r.assignment_id = a.assignment_id) AS has_report,
            EXISTS(SELECT 1 FROM assignment_plans p WHERE p.assignment_id = a.assignment_id) AS has_plan,
            EXISTS(SELECT 1 FROM assignment_solutions s WHERE s.assignment_id = a.assignment_id) AS has_solution
        FROM assignments a
        {where_sql}
        {order_sql}
    """
    with get_db_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [_row_to_summary(r) for r in rows]


def get_assignment_detail(
    assignment_id: str,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT a.*,
                (SELECT document_path FROM assignment_documents d WHERE d.assignment_id = a.assignment_id) AS doc_path,
                (SELECT solution_docx_path FROM assignment_solutions s WHERE s.assignment_id = a.assignment_id) AS sol_path,
                EXISTS(SELECT 1 FROM assignment_reports r WHERE r.assignment_id = a.assignment_id) AS has_report,
                EXISTS(SELECT 1 FROM assignment_plans p WHERE p.assignment_id = a.assignment_id) AS has_plan,
                EXISTS(SELECT 1 FROM assignment_solutions s WHERE s.assignment_id = a.assignment_id) AS has_solution
            FROM assignments a
            WHERE a.assignment_id = ?
            """,
            (assignment_id,),
        ).fetchone()
        if not row:
            return None

        detail = _row_to_summary(row)
        detail["document_path"] = row["doc_path"] or row["document_path"]
        detail["solution_docx_path"] = row["sol_path"]

        rep = conn.execute(
            """
            SELECT report_id, report_json, created_at
            FROM assignment_reports
            WHERE assignment_id = ?
            ORDER BY created_at DESC, report_id DESC
            LIMIT 1
            """,
            (assignment_id,),
        ).fetchone()
        if rep:
            try:
                parsed_rep = json.loads(rep["report_json"])
            except (TypeError, ValueError):
                parsed_rep = {}
            detail["report"] = {
                "report_id": rep["report_id"],
                "created_at": rep["created_at"],
                "topics": parsed_rep.get("topics", []),
                "resources": parsed_rep.get("resources", []),
                "implementation_steps": parsed_rep.get("implementation_steps", []),
            }
        else:
            detail["report"] = None

        plan_row = conn.execute(
            """
            SELECT plan_id, plan_json, created_at
            FROM assignment_plans
            WHERE assignment_id = ?
            ORDER BY created_at DESC, plan_id DESC
            LIMIT 1
            """,
            (assignment_id,),
        ).fetchone()
        if plan_row:
            try:
                parsed_plan = json.loads(plan_row["plan_json"])
            except (TypeError, ValueError):
                parsed_plan = {}
            tasks = []
            for t in parsed_plan.get("tasks", []):
                tasks.append(
                    {
                        "title": t.get("title", "Task"),
                        "description": t.get("description", ""),
                        "estimated_minutes": int(t.get("estimated_minutes", 0) or 0),
                        "priority": str(t.get("priority", "medium")).lower(),
                        "category": str(t.get("category", "general")).lower(),
                        "completed": bool(t.get("completed", False)),
                    }
                )
            detail["plan"] = {
                "plan_id": plan_row["plan_id"],
                "created_at": plan_row["created_at"],
                "tasks": tasks,
            }
        else:
            detail["plan"] = None

        return detail


def toggle_plan_task(
    assignment_id: str,
    task_index: int,
    completed: bool,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Persist task completion checkbox state in the latest assignment_plans row."""
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        plan_row = conn.execute(
            """
            SELECT plan_id, plan_json
            FROM assignment_plans
            WHERE assignment_id = ?
            ORDER BY created_at DESC, plan_id DESC
            LIMIT 1
            """,
            (assignment_id,),
        ).fetchone()
        if not plan_row:
            return None

        parsed = json.loads(plan_row["plan_json"])
        tasks = parsed.get("tasks", [])
        if task_index < 0 or task_index >= len(tasks):
            raise IndexError("Task index out of range")

        tasks[task_index]["completed"] = bool(completed)
        parsed["tasks"] = tasks
        conn.execute(
            "UPDATE assignment_plans SET plan_json = ? WHERE plan_id = ?",
            (json.dumps(parsed), plan_row["plan_id"]),
        )
    return get_assignment_detail(assignment_id, db_path=db_path)


def list_reports(
    assignment_id: str | None = None,
    limit: int = 50,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    init_db(db_path)
    where = "WHERE r.assignment_id = ?" if assignment_id else ""
    params: list[Any] = [assignment_id] if assignment_id else []
    params.append(limit)
    with get_db_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT r.report_id, r.assignment_id, r.report_json, r.created_at,
                   a.title AS assignment_title, a.course_name, a.risk_score, a.priority
            FROM assignment_reports r
            JOIN assignments a ON a.assignment_id = r.assignment_id
            {where}
            ORDER BY r.created_at DESC, r.report_id DESC
            LIMIT ?
            """,
            params,
        ).fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            try:
                data = json.loads(row["report_json"])
            except (TypeError, ValueError):
                data = {}
            topics = data.get("topics") or []
            resources = data.get("resources") or []
            steps = data.get("implementation_steps") or []
            summary = ", ".join(topics[:3]) if topics else (steps[0] if steps else "Research report")
            results.append(
                {
                    "report_id": row["report_id"],
                    "assignment_id": row["assignment_id"],
                    "assignment_title": row["assignment_title"],
                    "course_name": row["course_name"] or "Unknown Course",
                    "risk_score": row["risk_score"],
                    "priority": str(row["priority"]).lower() if row["priority"] else None,
                    "topics_count": len(topics),
                    "resources_count": len(resources),
                    "summary": summary,
                    "created_at": row["created_at"],
                }
            )
        return results


def get_dashboard_data(
    demo_mode: bool = False,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    assignments = list_assignments(sort_by="deadline", db_path=db_path)
    total = len(assignments)
    pending = sum(1 for a in assignments if a["status"] == "pending")
    planned = sum(1 for a in assignments if a["status"] == "planned")
    in_progress = sum(1 for a in assignments if a["status"] == "in_progress")
    completed = sum(1 for a in assignments if a["status"] == "completed")
    high_risk = [
        a for a in assignments
        if (a.get("risk_score") or 0) >= 0.7 and a["status"] != "completed"
    ]
    overdue = sum(1 for a in assignments if a["is_overdue"])

    with get_db_connection(db_path) as conn:
        uploaded_docs = conn.execute("SELECT COUNT(*) FROM assignment_documents").fetchone()[0]
        generated_sols = conn.execute("SELECT COUNT(*) FROM assignment_solutions").fetchone()[0]

    upcoming = [
        a for a in assignments
        if a["status"] != "completed" and a["deadline"]
    ][:6]

    recent = sorted(
        assignments,
        key=lambda a: a.get("first_seen") or "",
        reverse=True,
    )[:6]

    course_map: dict[str, dict[str, Any]] = {}
    for a in assignments:
        c = a["course_name"]
        if c not in course_map:
            course_map[c] = {
                "course_name": c,
                "total": 0,
                "pending": 0,
                "planned": 0,
                "in_progress": 0,
                "completed": 0,
            }
        course_map[c]["total"] += 1
        st = a["status"]
        if st in course_map[c]:
            course_map[c][st] += 1

    return {
        "stats": {
            "total": total,
            "pending": pending,
            "planned": planned,
            "in_progress": in_progress,
            "completed": completed,
            "high_risk": len(high_risk),
            "overdue": overdue,
            "uploaded_documents": int(uploaded_docs or 0),
            "generated_solutions": int(generated_sols or 0),
        },
        "upcoming_deadlines": upcoming,
        "recent_assignments": recent,
        "high_risk_assignments": sorted(
            high_risk, key=lambda x: x.get("risk_score") or 0, reverse=True
        )[:6],
        "course_distribution": list(course_map.values()),
        "recent_reports": list_reports(limit=5, db_path=db_path),
        "demo_mode": demo_mode,
    }


def list_courses_summary(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    assignments = list_assignments(sort_by="deadline", db_path=db_path)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for a in assignments:
        grouped.setdefault(a["course_name"], []).append(a)

    courses: list[dict[str, Any]] = []
    for course_name, items in grouped.items():
        upcoming = [a["deadline"] for a in items if a["deadline"] and a["status"] != "completed"]
        courses.append(
            {
                "course_id": items[0].get("course_id") or course_name,
                "course_name": course_name,
                "total_assignments": len(items),
                "pending_count": sum(1 for a in items if a["status"] == "pending"),
                "completed_count": sum(1 for a in items if a["status"] == "completed"),
                "high_risk_count": sum(
                    1 for a in items if (a.get("risk_score") or 0) >= 0.7 and a["status"] != "completed"
                ),
                "next_deadline": min(upcoming) if upcoming else None,
                "assignments": items,
            }
        )
    return courses


def create_solver_job(
    job_id: str,
    filename: str,
    file_path: str,
    assignment_id: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO solver_jobs (
                job_id, assignment_id, filename, file_path,
                status, stage, progress, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, 'queued', 'uploading', 10, ?, ?)
            """,
            (job_id, assignment_id, filename, file_path, now, now),
        )
    return get_solver_job(job_id, db_path=db_path)  # type: ignore[return-value]


def update_solver_job(
    job_id: str,
    *,
    status: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    questions: list[dict[str, Any]] | None = None,
    answers: list[dict[str, Any]] | None = None,
    output_file: str | None = None,
    error: str | None = None,
    db_path: str | Path | None = None,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    fields = ["updated_at = ?"]
    params: list[Any] = [now]

    if status is not None:
        fields.append("status = ?")
        params.append(status)
    if stage is not None:
        fields.append("stage = ?")
        params.append(stage)
    if progress is not None:
        fields.append("progress = ?")
        params.append(progress)
    if questions is not None:
        fields.append("questions_json = ?")
        params.append(json.dumps(questions))
    if answers is not None:
        fields.append("answers_json = ?")
        params.append(json.dumps(answers))
    if output_file is not None:
        fields.append("output_file = ?")
        params.append(output_file)
    if error is not None:
        fields.append("error = ?")
        params.append(error)

    params.append(job_id)
    with get_db_connection(db_path) as conn:
        conn.execute(
            f"UPDATE solver_jobs SET {', '.join(fields)} WHERE job_id = ?",
            params,
        )


def get_solver_job(
    job_id: str,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM solver_jobs WHERE job_id = ?",
            (job_id,),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        return {
            "job_id": d["job_id"],
            "assignment_id": d.get("assignment_id"),
            "filename": d["filename"],
            "status": d["status"],
            "stage": d["stage"],
            "progress": int(d.get("progress") or 0),
            "questions": json.loads(d["questions_json"]) if d.get("questions_json") else [],
            "answers": json.loads(d["answers_json"]) if d.get("answers_json") else [],
            "output_file": d.get("output_file"),
            "error": d.get("error"),
            "created_at": d["created_at"],
            "updated_at": d["updated_at"],
        }


__all__ = [
    "list_assignments",
    "get_assignment_detail",
    "toggle_plan_task",
    "list_reports",
    "get_dashboard_data",
    "list_courses_summary",
    "update_assignment_status",
    "create_solver_job",
    "update_solver_job",
    "get_solver_job",
]
