"""Risk Assessment Agent with deadline parsing, validation, and priority consistency."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.llms.gemini_llm import get_llm, retry_transient
from backend.models.schema import Evaluator

logger = logging.getLogger(__name__)


def compute_days_remaining(deadline: str | None) -> int | None:
    """Parse an ISO deadline string and return integer days remaining, or None."""
    if not deadline or not isinstance(deadline, str):
        return None
    raw = deadline.strip()
    if not raw:
        return None
    try:
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        due = datetime.fromisoformat(raw)
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        now = datetime.now(due.tzinfo)
        return (due - now).days
    except ValueError:
        return None


def priority_from_risk_score(risk_score: float) -> str:
    """Map a normalized [0.0, 1.0] risk score consistently to low/medium/high."""
    if risk_score >= 0.7:
        return "high"
    if risk_score >= 0.35:
        return "medium"
    return "low"


def validate_risk_output(
    raw_score: Any,
    days_left: int | None,
) -> tuple[float, str]:
    """Clamp risk_score to [0.0, 1.0], apply deadline floor, and derive priority."""
    try:
        score = float(raw_score)
    except (TypeError, ValueError):
        score = 0.5

    if score > 1.0 and score <= 10.0:
        # Normalize accidental 0-10 scale responses from LLM
        score = score / 10.0
    score = max(0.0, min(1.0, score))

    # Enforce deadline-aware floor for overdue or imminent assignments
    if days_left is not None:
        if days_left < 0:
            score = max(score, 0.9)
        elif days_left <= 1:
            score = max(score, 0.8)
        elif days_left <= 3:
            score = max(score, 0.65)

    score = round(score, 2)
    return score, priority_from_risk_score(score)


def risk_agent(state: dict[str, Any]) -> dict[str, Any]:
    """Assess academic risk score (0.0-1.0) and priority for an assignment."""
    assignment = state["assignment"]
    deadline = assignment.get("deadline") or ""
    days_left = compute_days_remaining(deadline)
    days_display = str(days_left) if days_left is not None else "Unknown (no deadline set)"

    prompt = f"""
You are an Academic Risk Assessment Agent.

Assignment:
Course: {assignment.get('course_name', 'Unknown')}
Title: {assignment.get('title', 'Untitled')}
Description: {assignment.get('description', '')}
Deadline: {deadline or 'Not specified'}
Days Remaining: {days_display}

Risk Factors:
1. Days remaining (past due or <= 1 day is critical; missing deadline adds moderate uncertainty)
2. Technical complexity
3. Research effort
4. Implementation effort
5. Report effort

Risk Scale (strictly 0.0 to 1.0):
- 0.00 - 0.34: low priority (Easy / ample time)
- 0.35 - 0.69: medium priority (Moderate effort or approaching deadline)
- 0.70 - 1.00: high priority (Difficult, overdue, or due very soon)

Return structured output only with risk_score in [0.0, 1.0] and priority in ['low', 'medium', 'high'].
"""

    try:
        llm = get_llm()
        result = retry_transient(
            lambda: llm.with_structured_output(Evaluator).invoke(prompt)
        )
        if result is None:
            raise ValueError("LLM returned empty response for risk assessment.")
        score, priority = validate_risk_output(result.risk_score, days_left)
        return {
            "risk_score": score,
            "priority": priority,
            "error": None,
        }
    except Exception as exc:
        logger.exception("Risk agent failed for %s", assignment.get("assignment_id"))
        return {
            "error": f"Risk assessment failed: {exc}",
        }
