#!/usr/bin/env python3
"""Validate assignment fields and emit a normalized JSON object."""
import json
import math
import sys
from datetime import date, datetime


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title is required and must be non-empty text.")
    description = data.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("description is required and must be non-empty text.")
    deadline = data.get("deadline")
    if deadline not in (None, ""):
        if not isinstance(deadline, str):
            raise ValueError("deadline must be an ISO 8601 string or null.")
        try:
            date.fromisoformat(deadline) if len(deadline) == 10 else datetime.fromisoformat(deadline.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("deadline must be YYYY-MM-DD or a valid ISO 8601 date-time.") from exc
    else:
        deadline = None
    for key in ("estimated_hours", "existing_workload_hours", "available_hours_per_day"):
        value = data.get(key)
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{key} must be a finite non-negative number or null.")
    complexity = data.get("complexity", "unknown")
    if complexity not in ("low", "medium", "high", "unknown", None):
        raise ValueError("complexity must be low, medium, high, or unknown.")
    course = data.get("course")
    if course is not None and not isinstance(course, str):
        raise ValueError("course must be text or null.")
    return {**data, "title": title.strip(), "description": description.strip(), "deadline": deadline, "course": course.strip() if course else None}


def main():
    try:
        value = validate(json.load(sys.stdin))
        print(json.dumps({"ok": True, "assignment": value}, ensure_ascii=False))
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        raise SystemExit(2)

if __name__ == "__main__":
    main()
