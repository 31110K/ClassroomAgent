"""Backward-compatible alias for calendar_service.py."""

from backend.services.calendar_service import (
    SCOPES,
    get_calendar_service,
    get_events,
)

__all__ = ["SCOPES", "get_calendar_service", "get_events"]
