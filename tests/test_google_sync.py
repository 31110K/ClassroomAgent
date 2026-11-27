"""Tests for Google Classroom & Calendar integration with mocked APIs."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from backend.agents.assignment_sync import (
    is_supplementary_assignment_event,
    sync_assignments,
)
from backend.services.classroom_service import format_classroom_due_date
from backend.services.google_auth import GoogleAPIError, GoogleAuthError, load_google_credentials
from database.db import get_db_connection


def _make_mock_classroom(courses_pages, coursework_by_course):
    service = MagicMock()

    courses_exec = MagicMock()
    courses_exec.list.return_value.execute.side_effect = courses_pages

    work_exec = MagicMock()

    def _coursework_list(**kwargs):
        cid = kwargs["courseId"]
        token = kwargs.get("pageToken")
        pages = coursework_by_course[cid]
        idx = 0 if token is None else int(token)
        req = MagicMock()
        req.execute.return_value = pages[idx]
        return req

    work_exec.list.side_effect = _coursework_list
    courses_exec.courseWork.return_value = work_exec
    service.courses.return_value = courses_exec
    return service


def _make_mock_calendar(events_by_cal):
    service = MagicMock()

    def _events_list(**kwargs):
        cal_id = kwargs["calendarId"]
        req = MagicMock()
        req.execute.return_value = {"items": events_by_cal.get(cal_id, [])}
        return req

    service.events.return_value.list.side_effect = _events_list
    return service


def test_format_classroom_due_date_handles_missing_and_valid() -> None:
    assert format_classroom_due_date(None) == ""
    assert format_classroom_due_date({}) == ""
    assert (
        format_classroom_due_date({"year": 2026, "month": 11, "day": 30}, {"hours": 18, "minutes": 30})
        == "2026-11-30T18:30:00Z"
    )


def test_calendar_event_filter_avoids_false_positives() -> None:
    assert not is_supplementary_assignment_event({"summary": "Assignment Discussion Office Hours"})
    assert not is_supplementary_assignment_event({"summary": "Weekly Lecture"})
    assert is_supplementary_assignment_event({"summary": "Assignment 2 Due"})
    assert is_supplementary_assignment_event(
        {"summary": "Project Milestone", "description": "https://classroom.google.com/c/1/a/2"}
    )


def test_sync_assignments_paginates_and_deduplicates(temp_db: Path) -> None:
    classroom = _make_mock_classroom(
        courses_pages=[
            {"courses": [{"id": "c1", "name": "AI", "calendarId": "cal1"}], "nextPageToken": "p2"},
            {"courses": [{"id": "c2", "name": "Networks"}], "nextPageToken": None},
        ],
        coursework_by_course={
            "c1": [
                {
                    "courseWork": [
                        {
                            "id": "w1",
                            "title": "Assignment 1",
                            "description": "Search algorithms",
                            "alternateLink": "https://classroom.google.com/c/c1/a/w1",
                            "dueDate": {"year": 2026, "month": 12, "day": 5},
                        }
                    ],
                    "nextPageToken": "1",
                },
                {
                    "courseWork": [
                        {
                            "id": "w2",
                            "title": "Assignment 2 (No Deadline)",
                            "description": "Optional reading",
                            "alternateLink": "https://classroom.google.com/c/c1/a/w2",
                        }
                    ],
                },
            ],
            "c2": [{"courseWork": []}],
        },
    )
    calendar = _make_mock_calendar(
        {
            "cal1": [
                # Duplicate of Classroom w1 -> should not create duplicate row
                {
                    "id": "ev1",
                    "summary": "Assignment 1",
                    "description": "https://classroom.google.com/c/c1/a/w1",
                    "start": {"dateTime": "2026-12-05T23:59:00Z"},
                },
                # Non-assignment office hours -> should be ignored
                {
                    "id": "ev2",
                    "summary": "Assignment Office Hours",
                    "start": {"dateTime": "2026-12-03T10:00:00Z"},
                },
            ]
        }
    )

    stats = sync_assignments(
        db_path=temp_db,
        classroom_service=classroom,
        calendar_service=calendar,
    )
    assert stats["courses_synced"] == 2
    assert stats["inserted"] == 2

    with get_db_connection(temp_db) as conn:
        rows = conn.execute("SELECT title, deadline FROM assignments").fetchall()
        assert len(rows) == 2
        deadlines = {r["title"]: r["deadline"] for r in rows}
        assert deadlines["Assignment 2 (No Deadline)"] == ""


def test_missing_token_raises_clear_auth_error(tmp_path: Path) -> None:
    missing_token = tmp_path / "missing_token.json"
    with pytest.raises(GoogleAuthError, match="OAuth token file not found"):
        load_google_credentials(token_path=missing_token)


def test_api_failure_not_silently_skipped(temp_db: Path) -> None:
    classroom = MagicMock()
    classroom.courses.return_value.list.return_value.execute.side_effect = OSError(
        "Network unreachable"
    )
    with pytest.raises(GoogleAPIError, match="Network or transport error"):
        sync_assignments(db_path=temp_db, classroom_service=classroom)
