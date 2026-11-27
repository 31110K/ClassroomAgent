"""Scheduled backend runner for syncing and planning assignments."""

from __future__ import annotations

import logging
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from apscheduler.schedulers.blocking import BlockingScheduler

from backend.agents.assignment_sync import (
    load_pending_assignments,
    sync_assignments,
)
from backend.agents.graph import academic_graph
from database.db import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def run_cycle() -> None:
    """Run one synchronization and LangGraph planning cycle."""
    logger.info("SYNC CYCLE STARTED")
    init_db()

    try:
        sync_stats = sync_assignments()
        logger.info("Sync summary: %s", sync_stats)
    except Exception as exc:
        logger.error("Assignment sync failed: %s", exc)
        return

    assignments = load_pending_assignments()
    logger.info("Pending Assignments: %d", len(assignments))

    for assignment in assignments:
        title = assignment.get("title", "Untitled")
        try:
            logger.info("Processing: %s", title)
            result = academic_graph.invoke(
                {
                    "assignment": assignment,
                    "is_document_uploaded": bool(assignment.get("document_uploaded", 0)),
                    "saved": False,
                    "error": None,
                }
            )
            if result.get("saved"):
                logger.info("Completed and saved: %s", title)
            else:
                logger.error(
                    "Failed to process %s: %s",
                    title,
                    result.get("error", "Unknown error"),
                )
        except Exception:
            logger.exception("Unhandled error processing %s", title)

    logger.info("Cycle Complete")


def main() -> None:
    scheduler = BlockingScheduler()
    scheduler.add_job(run_cycle, trigger="cron", hour=7, minute=0)
    run_cycle()
    logger.info("Scheduler Started")
    scheduler.start()


if __name__ == "__main__":
    main()
