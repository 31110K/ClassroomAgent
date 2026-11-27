#!/usr/bin/env python3
"""Deterministic assignment urgency assessment; JSON input on stdin."""
import json
import math
import sys
from datetime import date, datetime, time, timezone


def parse_deadline(raw):
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        raise ValueError("deadline must be an ISO 8601 string or null.")
    try:
        if len(raw) == 10:
            return datetime.combine(date.fromisoformat(raw), time.max).astimezone()
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.astimezone() if dt.tzinfo else dt.astimezone()
    except ValueError as exc:
        raise ValueError("deadline must be YYYY-MM-DD or a valid ISO 8601 date-time.") from exc


def _hours(value, name):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite non-negative number or null.")
    return float(value)


def calculate(data, now=None):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    for key in ("estimated_hours", "existing_workload_hours"):
        _hours(data.get(key), key)
    complexity = data.get("complexity", "unknown") or "unknown"
    if complexity not in ("low", "medium", "high", "unknown"):
        raise ValueError("complexity must be low, medium, high, or unknown.")
    deadline = parse_deadline(data.get("deadline"))
    now = now or datetime.now().astimezone()
    if now.tzinfo is None:
        now = now.astimezone()
    days_left = None if deadline is None else (deadline - now.astimezone(deadline.tzinfo)).total_seconds() / 86400
    # Fixed weighted components, all bounded [0,1]. Time captures deadline pressure.
    if days_left is None:
        time_risk = 0.35
    elif days_left < 0:
        time_risk = 1.0
    elif days_left <= 1:
        time_risk = 0.95
    elif days_left <= 3:
        time_risk = 0.80
    elif days_left <= 7:
        time_risk = 0.60
    elif days_left <= 14:
        time_risk = 0.40
    else:
        time_risk = 0.20
    complexity_risk = {"low": 0.20, "medium": 0.55, "high": 0.90, "unknown": 0.50}[complexity]
    hours = _hours(data.get("estimated_hours"), "estimated_hours")
    workload_risk = 0.50 if hours is None else min(hours / 12.0, 1.0)
    existing = _hours(data.get("existing_workload_hours"), "existing_workload_hours")
    load_risk = 0.0 if existing is None else min(existing / 20.0, 1.0)
    missing = 0.15 if hours is None else 0.0
    if not data.get("description"):
        missing += 0.10
    if not data.get("deadline"):
        missing += 0.10
    # Normalize weighted known factors then add explicit missing-information penalty.
    base = 0.50*time_risk + 0.25*complexity_risk + 0.15*workload_risk + 0.10*load_risk
    score = round(min(1.0, max(0.0, base + missing)), 2)
    band = "high" if score >= .70 else "medium" if score >= .35 else "low"
    return {"risk_score": score, "risk_band": band, "days_remaining": None if days_left is None else round(days_left, 2), "components": {"time_pressure": round(time_risk, 2), "complexity": round(complexity_risk, 2), "estimated_workload": round(workload_risk, 2), "existing_workload": round(load_risk, 2), "missing_information_penalty": round(missing, 2)}, "method": "0.50*time + 0.25*complexity + 0.15*estimated workload + 0.10*existing workload + missing-information penalty; clipped to [0,1]"}


def main():
    try:
        print(json.dumps({"ok": True, **calculate(json.load(sys.stdin))}, ensure_ascii=False))
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        raise SystemExit(2)

if __name__ == "__main__":
    main()
