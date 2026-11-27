"""Execution Agent: atomically persists risk, report, plan, and status."""

from __future__ import annotations

import logging
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import save_assignment_analysis

logger = logging.getLogger(__name__)


def execution_agent(state: dict[str, Any]) -> dict[str, Any]:
    """Persist report, plan, risk score, and status in one DB transaction."""
    if state.get("error"):
        return {
            "saved": False,
            "error": state["error"],
        }

    assignment_id = state["assignment"]["assignment_id"]
    report = state.get("report")
    plan = state.get("plan")
    if not report or not plan:
        return {
            "saved": False,
            "error": "Cannot mark assignment planned without both report and plan.",
        }

    try:
        save_assignment_analysis(
            assignment_id,
            risk_score=state.get("risk_score"),
            priority=state.get("priority"),
            report=report,
            plan=plan,
            status="planned",
            db_path=state.get("db_path"),
        )
        return {"saved": True, "error": None}
    except Exception as exc:
        logger.exception("Execution agent failed for %s", assignment_id)
        return {
            "saved": False,
            "error": f"Failed to persist assignment analysis: {exc}",
        }
