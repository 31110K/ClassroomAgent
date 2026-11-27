"""Background workflow service for LangGraph planning and Assignment Solver jobs."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import logging
from pathlib import Path
from typing import Any

from backend.agents.execution_agent import execution_agent
from backend.agents.graph import academic_graph
from backend.agents.planner_agent import planner_agent
from backend.agents.research_agent import research_agent
from backend.agents.risk_agent import risk_agent
from backend.repositories.assignment_repo import (
    get_assignment_detail,
    update_solver_job,
)
from backend.solver.docx_generator import generate_docx
from backend.solver.file_manager import build_output_docx_path
from backend.solver.nodes import (
    coder,
    document_parser,
    question_extractor,
    research_theory,
    result_aggregator,
)
from database.db import get_db_connection
from database.save_solution import save_solution

logger = logging.getLogger(__name__)
_EXECUTOR = ThreadPoolExecutor(max_workers=4)


def run_academic_workflow(
    assignment_id: str,
    mode: str = "full",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run risk analysis, research+planning, or full academic graph."""
    detail = get_assignment_detail(assignment_id, db_path=db_path)
    if not detail:
        raise ValueError(f"Assignment {assignment_id!r} not found.")

    state: dict[str, Any] = {
        "assignment": {
            "assignment_id": detail["assignment_id"],
            "course_id": detail.get("course_id") or "",
            "course_name": detail["course_name"],
            "title": detail["title"],
            "description": detail.get("description") or "",
            "deadline": detail.get("deadline") or "",
            "classroom_link": detail.get("classroom_link") or "",
        },
        "is_document_uploaded": bool(detail.get("document_uploaded")),
        "db_path": str(db_path) if db_path else None,
        "saved": False,
        "error": None,
    }

    if mode == "analyze":
        res = risk_agent(state)
        if res.get("error"):
            raise RuntimeError(res["error"])
        with get_db_connection(db_path) as conn:
            conn.execute(
                """
                UPDATE assignments
                SET risk_score = ?, priority = ?
                WHERE assignment_id = ?
                """,
                (res["risk_score"], res["priority"], assignment_id),
            )
        return res

    if mode == "execute":
        if detail.get("report") and detail.get("plan"):
            state["report"] = {
                "topics": detail["report"]["topics"],
                "resources": detail["report"]["resources"],
                "implementation_steps": detail["report"]["implementation_steps"],
            }
            state["plan"] = {"tasks": detail["plan"]["tasks"]}
            state["risk_score"] = detail.get("risk_score")
            state["priority"] = detail.get("priority")
            res = execution_agent(state)
            if not res.get("saved"):
                raise RuntimeError(res.get("error") or "Execution failed")
            return res
        # Fall through to full graph if no report/plan exists yet

    result = academic_graph.invoke(state)
    if result.get("error"):
        raise RuntimeError(result["error"])
    return result


def submit_academic_workflow(
    assignment_id: str,
    mode: str = "full",
    db_path: str | Path | None = None,
) -> None:
    """Submit an academic LangGraph workflow to run asynchronously."""
    def _task():
        try:
            run_academic_workflow(assignment_id, mode=mode, db_path=db_path)
        except Exception:
            logger.exception("Background academic workflow (%s) failed for %s", mode, assignment_id)

    _EXECUTOR.submit(_task)


def run_solver_job(
    job_id: str,
    file_path: str,
    metadata: dict[str, Any],
    db_path: str | Path | None = None,
) -> None:
    """Execute the Assignment Solver pipeline with stage-by-stage progress updates."""
    try:
        update_solver_job(job_id, status="running", stage="extracting_text", progress=20, db_path=db_path)
        parsed_state = document_parser({"file_path": file_path})
        assignment_text = parsed_state["assignment"]

        update_solver_job(job_id, stage="identifying_questions", progress=40, db_path=db_path)
        q_state = question_extractor({"assignment": assignment_text})
        questions = q_state["questions"]
        update_solver_job(
            job_id,
            stage="generating_answers",
            progress=55,
            questions=questions,
            db_path=db_path,
        )

        theory_answers: list[dict[str, Any]] = []
        code_answers: list[dict[str, Any]] = []
        total_q = max(len(questions), 1)
        for idx, q in enumerate(questions, start=1):
            if q.get("type") == "coding":
                res = coder(q)
                code_answers.extend(res.get("code_answers", []))
            else:
                res = research_theory(q)
                theory_answers.extend(res.get("theory_answers", []))
            pct = 55 + int((idx / total_q) * 30)
            update_solver_job(job_id, progress=min(pct, 85), db_path=db_path)

        update_solver_job(job_id, stage="preparing_document", progress=90, db_path=db_path)
        agg = result_aggregator(
            {
                "questions": questions,
                "theory_answers": theory_answers,
                "code_answers": code_answers,
            }
        )
        final_answers = agg["final_answers"]

        assignment_id = str(metadata.get("assignment_id") or job_id)
        output_file = build_output_docx_path(assignment_id)
        generate_docx(final_answers, output_file, metadata=metadata)

        if metadata.get("assignment_id"):
            save_solution(metadata["assignment_id"], str(output_file), db_path=db_path)

        update_solver_job(
            job_id,
            status="completed",
            stage="completed",
            progress=100,
            answers=final_answers,
            output_file=str(output_file),
            db_path=db_path,
        )
    except Exception as exc:
        logger.exception("Solver job %s failed", job_id)
        update_solver_job(
            job_id,
            status="failed",
            stage="failed",
            progress=100,
            error=str(exc),
            db_path=db_path,
        )


def submit_solver_job(
    job_id: str,
    file_path: str,
    metadata: dict[str, Any],
    db_path: str | Path | None = None,
) -> None:
    """Submit an Assignment Solver job to the background executor."""
    _EXECUTOR.submit(run_solver_job, job_id, file_path, metadata, db_path)
