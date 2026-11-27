"""Google Calendar API integration with pagination and incremental sync."""

from __future__ import annotations

from typing import Any

from googleapiclient.errors import HttpError

from backend.services.google_auth import (
    build_google_service,
    handle_google_api_error,
)

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
]


def get_calendar_service(service: Any = None):
    """Return an authenticated Google Calendar API client."""
    if service is not None:
        return service
    return build_google_service("calendar", "v3")


def get_events(
    calendar_id: str,
    updated_min: str | None = None,
    time_min: str | None = None,
    service: Any = None,
) -> list[dict[str, Any]]:
    """Retrieve all events for a calendar across all pages."""
    client = get_calendar_service(service)
    items: list[dict[str, Any]] = []
    page_token: str | None = None

    try:
        while True:
            kwargs: dict[str, Any] = {
                "calendarId": calendar_id,
                "maxResults": 250,
                "singleEvents": True,
            }
            if page_token:
                kwargs["pageToken"] = page_token
            if updated_min:
                kwargs["updatedMin"] = updated_min
            if time_min:
                kwargs["timeMin"] = time_min

            response = client.events().list(**kwargs).execute()
            items.extend(response.get("items", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break
    except (HttpError, OSError, TimeoutError) as exc:
        raise handle_google_api_error(
            exc, f"Fetching calendar events for {calendar_id}"
        ) from exc

    return items
