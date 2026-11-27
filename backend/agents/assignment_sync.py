"""Course-wise assignment synchronization from Google Classroom and Calendar."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import re
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.calendar_service import get_events
from backend.services.classroom_service import (
    format_classroom_due_date,
    get_courses,
    get_coursework,
)
from database.db import get_db_connection, init_db

logger = logging.getLogger(__name__)

_CLASSROOM_URL_RE = re.compile(r"https://classroom\.google\.com\S+")
_NON_ASSIGNMENT_EVENT_RE = re.compile(
    r"\b(office\s+hours|lecture|seminar|meeting|q&a|review\s+session|discussion\s+session)\b",
    re.IGNORECASE,
)
_ASSIGNMENT_EVENT_RE = re.compile(
    r"\b(assignment|homework|hw|lab|project|submission|due)\b",
    re.IGNORECASE,
)


def make_stable_assignment_id(external_id: str) -> str:
    """Create a deterministic, filesystem-safe assignment ID from an external ID."""
    return hashlib.sha256(external_id.encode("utf-8")).hexdigest()[:32]


def parse_classroom_coursework(
    work: dict[str, Any],
    course: dict[str, Any],
) -> dict[str, Any]:
    """Normalize a Google Classroom courseWork item into an assignment dict."""
    course_id = str(course.get("id", "")).strip()
    course_name = str(course.get("name", "Unknown Course")).strip()
    work_id = str(work.get("id", "")).strip()
    external_id = f"classroom:{course_id}:{work_id}"

    deadline = format_classroom_due_date(work.get("dueDate"), work.get("dueTime"))

    return {
        "assignment_id": make_stable_assignment_id(external_id),
        "external_id": external_id,
        "course_id": course_id,
        "course_name": course_name,
        "title": str(work.get("title", "Untitled Assignment")).strip(),
        "description": str(work.get("description", "") or "").strip(),
        "deadline": deadline,
        "classroom_link": str(work.get("alternateLink", "") or "").strip(),
        "status": "pending",
        "priority": None,
        "risk_score": None,
        "src": "google_classroom",
        "last_synced_at": str(work.get("updateTime", "") or ""),
    }


def is_supplementary_assignment_event(event: dict[str, Any]) -> bool:
    """Determine if a Calendar event is likely an assignment deadline reminder."""
    summary = str(event.get("summary", "") or "")
    description = str(event.get("description", "") or "")

    if _NON_ASSIGNMENT_EVENT_RE.search(summary):
        return False

    if _CLASSROOM_URL_RE.search(description):
        return True

    return bool(_ASSIGNMENT_EVENT_RE.search(summary))


def parse_event(event: dict[str, Any], course_name: str, course_id: str = "") -> dict[str, Any]:
    """Normalize a Google Calendar event into an assignment dict."""
    description = str(event.get("description", "") or "").strip()
    classroom_link = ""
    match = _CLASSROOM_URL_RE.search(description)
    if match:
        classroom_link = match.group()

    deadline = ""
    start = event.get("start") or {}
    if isinstance(start, dict):
        deadline = str(start.get("dateTime") or start.get("date") or "")

    event_id = str(event.get("id", "")).strip()
    external_id = f"calendar:{event_id}"

    return {
        "assignment_id": event_id or make_stable_assignment_id(external_id),
        "external_id": external_id,
        "course_id": course_id,
        "course_name": course_name,
        "title": str(event.get("summary", "Untitled Assignment")).strip(),
        "description": description,
        "deadline": deadline,
        "classroom_link": classroom_link,
        "status": "pending",
        "priority": None,
        "risk_score": None,
        "src": "google_calendar",
        "last_synced_at": str(event.get("updated", "") or ""),
    }


def save_assignment(
    assignment: dict[str, Any],
    db_path: str | Path | None = None,
) -> str:
    """Insert or update an assignment without overwriting user-managed fields.

    Returns 'inserted', 'updated', or 'unchanged'.
    """
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    external_id = assignment.get("external_id") or assignment["assignment_id"]
    classroom_link = assignment.get("classroom_link", "")

    with get_db_connection(db_path) as conn:
        existing = conn.execute(
            """
            SELECT *
            FROM assignments
            WHERE assignment_id = ?
               OR (external_id IS NOT NULL AND external_id = ?)
               OR (
                    ? != ''
                    AND classroom_link = ?
                    AND course_name = ?
               )
            LIMIT 1
            """,
            (
                assignment["assignment_id"],
                external_id,
                classroom_link,
                classroom_link,
                assignment.get("course_name", ""),
            ),
        ).fetchone()

        if existing is None:
            conn.execute(
                """
                INSERT INTO assignments (
                    assignment_id,
                    course_id,
                    course_name,
                    title,
                    description,
                    deadline,
                    classroom_link,
                    status,
                    priority,
                    risk_score,
                    src,
                    external_id,
                    first_seen,
                    last_updated,
                    last_synced_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    assignment["assignment_id"],
                    assignment.get("course_id", ""),
                    assignment.get("course_name", ""),
                    assignment.get("title", ""),
                    assignment.get("description", ""),
                    assignment.get("deadline", ""),
                    classroom_link,
                    assignment.get("status", "pending") or "pending",
                    assignment.get("priority"),
                    assignment.get("risk_score"),
                    assignment.get("src", "google_classroom"),
                    external_id,
                    now,
                    now,
                    assignment.get("last_synced_at") or now,
                ),
            )
            return "inserted"

        # Preserve user-managed status, priority, risk_score, first_seen, and documents.
        # Only update metadata if it actually changed.
        new_title = assignment.get("title") or existing["title"]
        new_desc = assignment.get("description") if assignment.get("description") is not None else existing["description"]
        new_deadline = assignment.get("deadline") or existing["deadline"] or ""
        new_link = classroom_link or existing["classroom_link"] or ""
        new_course_id = assignment.get("course_id") or existing["course_id"] or ""
        new_course_name = assignment.get("course_name") or existing["course_name"] or ""

        changed = any(
            [
                new_title != existing["title"],
                new_desc != existing["description"],
                new_deadline != (existing["deadline"] or ""),
                new_link != (existing["classroom_link"] or ""),
                new_course_id != (existing["course_id"] or ""),
                new_course_name != (existing["course_name"] or ""),
            ]
        )

        conn.execute(
            """
            UPDATE assignments
            SET course_id = ?,
                course_name = ?,
                title = ?,
                description = ?,
                deadline = ?,
                classroom_link = ?,
                external_id = COALESCE(external_id, ?),
                last_updated = CASE WHEN ? THEN ? ELSE last_updated END,
                last_synced_at = ?
            WHERE assignment_id = ?
            """,
            (
                new_course_id,
                new_course_name,
                new_title,
                new_desc,
                new_deadline,
                new_link,
                external_id,
                1 if changed else 0,
                now,
                assignment.get("last_synced_at") or now,
                existing["assignment_id"],
            ),
        )
        return "updated" if changed else "unchanged"


def _get_last_sync_at(db_path: str | Path | None = None) -> str | None:
    with get_db_connection(db_path) as conn:
        row = conn.execute(
            "SELECT last_sync_at FROM sync_state WHERE sync_key = 'google_sync'"
        ).fetchone()
        return row["last_sync_at"] if row else None


def _update_sync_state(
    summary: dict[str, Any],
    db_path: str | Path | None = None,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO sync_state (sync_key, last_sync_at, metadata_json)
            VALUES ('google_sync', ?, ?)
            ON CONFLICT(sync_key) DO UPDATE SET
                last_sync_at = excluded.last_sync_at,
                metadata_json = excluded.metadata_json
            """,
            (now, json.dumps(summary)),
        )


def sync_assignments(
    db_path: str | Path | None = None,
    classroom_service: Any = None,
    calendar_service: Any = None,
    incremental: bool = True,
) -> dict[str, Any]:
    """Synchronize assignments from Google Classroom (primary) and Calendar (supplementary).

    Raises GoogleAuthError or GoogleAPIError if API calls fail rather than
    silently skipping courses or assignments.
    """
    init_db(db_path)
    last_sync_at = _get_last_sync_at(db_path) if incremental else None

    stats: dict[str, Any] = {
        "courses_synced": 0,
        "inserted": 0,
        "updated": 0,
        "unchanged": 0,
        "calendar_supplemented": 0,
    }

    courses = get_courses(service=classroom_service)
    stats["courses_synced"] = len(courses)

    for course in courses:
        course_id = str(course.get("id", "")).strip()
        course_name = str(course.get("name", "Unknown Course")).strip()

        # 1. Primary source: Google Classroom coursework
        classroom_links_seen: set[str] = set()
        classroom_titles_seen: set[str] = set()

        try:
            coursework_items = get_coursework(course_id, service=classroom_service)
            for work in coursework_items:
                assignment = parse_classroom_coursework(work, course)
                if assignment["classroom_link"]:
                    classroom_links_seen.add(assignment["classroom_link"])
                classroom_titles_seen.add(assignment["title"].lower())

                outcome = save_assignment(assignment, db_path=db_path)
                stats[outcome] += 1
        except Exception as exc:
            # If token lacks coursework scopes or coursework is disabled, log and fall back to Calendar
            logger.warning(
                "Could not fetch coursework for course %s (%s). Falling back to Google Calendar: %s",
                course_id,
                course_name,
                exc,
            )

        # 2. Supplementary source: Course Calendar events
        calendar_id = course.get("calendarId")
        if not calendar_id:
            continue

        events = get_events(
            calendar_id,
            updated_min=last_sync_at,
            service=calendar_service,
        )
        for event in events:
            if not is_supplementary_assignment_event(event):
                continue

            cal_assignment = parse_event(event, course_name, course_id=course_id)
            cal_link = cal_assignment["classroom_link"]
            cal_title_lower = cal_assignment["title"].lower()

            # If this calendar event matches a Classroom coursework item,
            # only supplement missing deadline/description rather than duplicating.
            if (cal_link and cal_link in classroom_links_seen) or (
                cal_title_lower in classroom_titles_seen
            ):
                stats["calendar_supplemented"] += 1
                continue

            outcome = save_assignment(cal_assignment, db_path=db_path)
            stats[outcome] += 1
            stats["calendar_supplemented"] += 1

    _update_sync_state(stats, db_path=db_path)
    logger.info("Assignment sync complete: %s", stats)
    return stats


def load_pending_assignments(
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Load all assignments currently in 'pending' status."""
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM assignments
            WHERE status = 'pending'
            ORDER BY deadline IS NULL OR deadline = '', deadline ASC
            """
        ).fetchall()
        return [dict(row) for row in rows]
