"""Google Classroom API integration with pagination and error handling."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from googleapiclient.errors import HttpError

from backend.services.google_auth import (
    build_google_service,
    handle_google_api_error,
)

SCOPES = [
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.coursework.me.readonly",
]


def get_classroom_service(service: Any = None):
    """Return an authenticated Google Classroom API client."""
    if service is not None:
        return service
    return build_google_service("classroom", "v1")


def get_courses(
    course_states: list[str] | None = None,
    service: Any = None,
) -> list[dict[str, Any]]:
    """Retrieve all Google Classroom courses across all pages."""
    client = get_classroom_service(service)
    states = course_states if course_states is not None else ["ACTIVE"]
    courses: list[dict[str, Any]] = []
    page_token: str | None = None

    try:
        while True:
            request = client.courses().list(
                courseStates=states,
                pageSize=100,
                pageToken=page_token,
            )
            response = request.execute()
            courses.extend(response.get("courses", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break
    except (HttpError, OSError, TimeoutError) as exc:
        raise handle_google_api_error(exc, "Fetching Google Classroom courses") from exc

    return courses


def get_coursework(
    course_id: str,
    course_work_states: list[str] | None = None,
    service: Any = None,
) -> list[dict[str, Any]]:
    """Retrieve all coursework items for a course across all pages."""
    client = get_classroom_service(service)
    states = course_work_states if course_work_states is not None else ["PUBLISHED"]
    items: list[dict[str, Any]] = []
    page_token: str | None = None

    try:
        while True:
            request = client.courses().courseWork().list(
                courseId=course_id,
                courseWorkStates=states,
                pageSize=100,
                pageToken=page_token,
            )
            response = request.execute()
            items.extend(response.get("courseWork", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break
    except (HttpError, OSError, TimeoutError) as exc:
        raise handle_google_api_error(
            exc, f"Fetching coursework for course {course_id}"
        ) from exc

    return items


def format_classroom_due_date(
    due_date: dict[str, Any] | None,
    due_time: dict[str, Any] | None = None,
) -> str:
    """Convert Classroom dueDate/dueTime dicts to an ISO-8601 string or ''."""
    if not due_date or not all(k in due_date for k in ("year", "month", "day")):
        return ""

    year = int(due_date["year"])
    month = int(due_date["month"])
    day = int(due_date["day"])

    if due_time and "hours" in due_time:
        hours = int(due_time.get("hours", 23))
        minutes = int(due_time.get("minutes", 59))
        seconds = int(due_time.get("seconds", 0))
        dt = datetime(year, month, day, hours, minutes, seconds, tzinfo=timezone.utc)
        return dt.isoformat().replace("+00:00", "Z")

    dt = datetime(year, month, day, 23, 59, 0, tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")
