#!/usr/bin/env python3
"""Make a simple sequential study schedule from JSON input."""
import json
import math
import sys
from datetime import date, datetime, timedelta


def generate(data):
    tasks = data.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("tasks must be a non-empty array of task objects.")
    deadline_raw = data.get("deadline")
    if not isinstance(deadline_raw, str) or not deadline_raw:
        raise ValueError("A valid deadline is required to generate dated plan milestones.")
    try:
        deadline = date.fromisoformat(deadline_raw[:10])
    except ValueError as exc:
        raise ValueError("deadline must start with a valid YYYY-MM-DD date.") from exc
    start_raw = data.get("start_date")
    try:
        start = date.fromisoformat(start_raw) if start_raw else date.today()
    except ValueError as exc:
        raise ValueError("start_date must be YYYY-MM-DD.") from exc
    daily = data.get("available_hours_per_day")
    if isinstance(daily, bool) or not isinstance(daily, (int, float)) or not math.isfinite(daily) or daily <= 0:
        raise ValueError("available_hours_per_day must be a positive finite number.")
    if deadline < start:
        raise ValueError("Deadline is before the plan start date; use a triage plan without dated milestones.")
    remaining = deadline - start
    usable_days = max(1, remaining.days)
    # Reserve final calendar day for review/submission; schedule work only before it.
    work_days = max(1, usable_days - 1)
    output, cursor = [], start
    for i, task in enumerate(tasks):
        if not isinstance(task, dict) or not isinstance(task.get("title"), str) or not task["title"].strip():
            raise ValueError(f"tasks[{i}] needs a non-empty title.")
        minutes = task.get("estimated_minutes", 30)
        if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or not math.isfinite(minutes) or minutes <= 0:
            raise ValueError(f"tasks[{i}].estimated_minutes must be a positive number.")
        due_offset = min(work_days - 1, ((i + 1) * work_days - 1) // len(tasks))
        suggested = start + timedelta(days=due_offset)
        output.append({"title": task["title"].strip(), "estimated_minutes": int(minutes), "dependency": task.get("dependency"), "suggested_date": suggested.isoformat(), "milestone": task.get("milestone", "")})
    output.append({"title": "Final review and submission preparation", "estimated_minutes": 30, "dependency": output[-1]["title"], "suggested_date": deadline.isoformat(), "milestone": "Check rubric, citations, file format, and submission confirmation"})
    total_minutes = sum(t["estimated_minutes"] for t in output)
    capacity = max(0, usable_days) * float(daily) * 60
    return {"tasks": output, "total_estimated_minutes": total_minutes, "available_minutes_before_deadline": round(capacity), "feasible_by_estimate": total_minutes <= capacity, "note": "Dates are calendar-day suggestions and must be adjusted for the learner's timezone, availability, and dependencies."}


def main():
    try:
        print(json.dumps({"ok": True, **generate(json.load(sys.stdin))}, ensure_ascii=False))
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        raise SystemExit(2)

if __name__ == "__main__":
    main()
