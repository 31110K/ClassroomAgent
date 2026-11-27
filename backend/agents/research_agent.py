"""Research Agent with URL validation and empty-response handling."""

from __future__ import annotations

import logging
from pathlib import Path
import sys
from typing import Any
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.llms.gemini_llm import get_llm, retry_transient
from backend.models.schema import ResearchOutput

logger = logging.getLogger(__name__)


def is_valid_http_url(url: str | None) -> bool:
    """Validate that a URL uses http/https with a non-empty network location."""
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc) and "." in parsed.netloc


def normalize_research_report(raw: ResearchOutput | dict[str, Any]) -> dict[str, Any]:
    """Validate and clean research topics, resources, and implementation steps."""
    data = raw.model_dump() if hasattr(raw, "model_dump") else dict(raw)

    topics = [
        str(t).strip()
        for t in (data.get("topics") or [])
        if str(t).strip()
    ]
    steps = [
        str(s).strip()
        for s in (data.get("implementation_steps") or [])
        if str(s).strip()
    ]

    cleaned_resources: list[dict[str, str]] = []
    seen_titles: set[str] = set()
    for res in data.get("resources") or []:
        if not isinstance(res, dict):
            continue
        title = str(res.get("title", "")).strip()
        why = str(res.get("why_useful", "")).strip()
        if not title or title.lower() in seen_titles:
            continue
        seen_titles.add(title.lower())
        raw_url = str(res.get("url", "") or "").strip()
        valid_url = raw_url if is_valid_http_url(raw_url) else ""
        source_name = str(res.get("source_name", "") or "").strip()
        cleaned_resources.append(
            {
                "title": title,
                "url": valid_url,
                "source_name": source_name,
                "why_useful": why or "Supports core assignment concepts.",
            }
        )

    if not topics:
        raise ValueError("Research agent produced no valid topics.")
    if not steps:
        raise ValueError("Research agent produced no implementation steps.")

    return {
        "topics": topics,
        "resources": cleaned_resources,
        "implementation_steps": steps,
    }


def research_agent(state: dict[str, Any]) -> dict[str, Any]:
    """Generate research topics, verified-format resources, and implementation steps."""
    if state.get("error"):
        return {}

    assignment = state["assignment"]
    prompt = f"""
You are an Academic Research Assistant.
DO NOT solve the assignment directly.

Assignment:
Course: {assignment.get('course_name', 'Unknown')}
Title: {assignment.get('title', 'Untitled')}
Description: {assignment.get('description', '')}

Generate:
1. topics: Specific academic concepts and subtopics to study.
2. resources: Authoritative learning resources (official documentation, textbooks, university guides).
   For each resource provide:
   - title
   - source_name (e.g., "Python Docs", "MIT OpenCourseWare", "GeeksforGeeks", "Textbook")
   - url (only provide a real well-known root/section URL you are certain exists; otherwise leave "")
   - why_useful
   NEVER invent or fabricate fake URLs or fake paper citations.
3. implementation_steps: Clear, ordered steps to approach the assignment.

Return structured output only.
"""

    try:
        llm = get_llm()
        result = retry_transient(
            lambda: llm.with_structured_output(ResearchOutput).invoke(prompt)
        )
        if result is None:
            raise ValueError("LLM returned empty response for research.")
        report = normalize_research_report(result)
        return {"report": report, "error": None}
    except Exception as exc:
        logger.exception("Research agent failed for %s", assignment.get("assignment_id"))
        return {"error": f"Research generation failed: {exc}"}
