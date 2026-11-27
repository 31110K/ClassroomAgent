"""Planner Agent with task validation, duration clamping, and deduplication."""

from __future__ import annotations

import logging
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.llms.gemini_llm import get_llm, retry_transient
from backend.models.schema import PlannerOutput

logger = logging.getLogger(__name__)

VALID_PRIORITIES = {"low", "medium", "high"}


def normalize_plan_tasks(raw: PlannerOutput | dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Validate, deduplicate, and normalize planner tasks."""
    data = raw.model_dump() if hasattr(raw, "model_dump") else dict(raw)
    raw_tasks = data.get("tasks") or []

    tasks: list[dict[str, Any]] = []
    seen_titles: set[str] = set()

    for task in raw_tasks:
        if not isinstance(task, dict):
            continue
        title = str(task.get("title", "")).strip()
        if not title:
            continue
        norm_key = title.lower()
        if norm_key in seen_titles:
            continue
        seen_titles.add(norm_key)

        description = str(task.get("description", "")).strip() or title
        try:
            minutes = int(task.get("estimated_minutes", 30))
        except (TypeError, ValueError):
            minutes = 30
        minutes = max(5, min(600, minutes))

        priority = str(task.get("priority", "medium")).strip().lower()
        if priority not in VALID_PRIORITIES:
            priority = "medium"

        category = str(task.get("category", "general") or "general").strip().lower()

        tasks.append(
            {
                "title": title,
                "description": description,
                "estimated_minutes": minutes,
                "priority": priority,
                "category": category,
            }
        )

    if not tasks:
        raise ValueError("Planner agent produced no valid tasks.")

    return {"tasks": tasks}


def planner_agent(state: dict[str, Any]) -> dict[str, Any]:
    """Create a structured, achievable execution plan from research output."""
    if state.get("error"):
        return {}

    assignment = state["assignment"]
    report = state.get("report") or {}

    prompt = f"""
You are an Academic Planning Agent.

Assignment:
Course: {assignment.get('course_name', 'Unknown')}
Title: {assignment.get('title', 'Untitled')}
Description: {assignment.get('description', '')}

Research Topics:
{report.get('topics', [])}

Implementation Steps:
{report.get('implementation_steps', [])}

IMPORTANT:
Generate practical, non-duplicate tasks using the research topics directly.
Include Learning, Implementation, Testing, and Report tasks.
- estimated_minutes must be realistic (between 15 and 240 minutes per task)
- priority must be strictly lowercase: 'low', 'medium', or 'high'
- category must be one of: 'learning', 'implementation', 'testing', 'report'

Return structured output only.
"""

    try:
        llm = get_llm()
        result = retry_transient(
            lambda: llm.with_structured_output(PlannerOutput).invoke(prompt)
        )
        if result is None:
            raise ValueError("LLM returned empty response for planner.")
        plan = normalize_plan_tasks(result)
        return {"plan": plan, "error": None}
    except Exception as exc:
        logger.exception("Planner agent failed for %s", assignment.get("assignment_id"))
        return {"error": f"Planning failed: {exc}"}
