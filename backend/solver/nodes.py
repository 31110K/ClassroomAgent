"""LangGraph nodes for the Assignment Solver workflow."""

from __future__ import annotations

import logging
from pathlib import Path
import re
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from langgraph.types import Send

from backend.llms.gemini_llm import get_llm, retry_transient
from config import SOLVER_GEMINI_MODEL
from backend.solver.docx_generator import generate_docx
from backend.solver.file_manager import build_output_docx_path
from backend.solver.models import CodeOutput, ExtractedQuestions
from backend.solver.parser import parse_document
from backend.solver.prompts import (
    CODING_PROMPT,
    QUESTION_EXTRACTION_PROMPT,
    THEORY_PROMPT,
)

logger = logging.getLogger(__name__)


def _natural_question_key(qid: Any) -> tuple[int, str]:
    """Sort key supporting numeric (1, 2) and subquestion ('1a', '1b') IDs."""
    raw = str(qid).strip()
    match = re.match(r"^(\d+)(.*)$", raw)
    if match:
        return int(match.group(1)), match.group(2).lower()
    return (10**9, raw.lower())


def validate_extracted_questions(
    questions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Validate extracted questions and resolve duplicate question IDs."""
    if not questions:
        raise ValueError("No questions could be extracted from the document.")

    cleaned: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_texts: set[str] = set()

    for idx, q in enumerate(questions, start=1):
        text = str(q.get("question", "")).strip()
        if not text:
            continue
        norm_text = re.sub(r"\s+", " ", text.lower())
        if norm_text in seen_texts:
            continue
        seen_texts.add(norm_text)

        raw_id = q.get("question_id")
        qid_str = str(raw_id).strip() if raw_id is not None and str(raw_id).strip() else str(idx)
        if qid_str in seen_ids:
            suffix = 2
            while f"{qid_str}_{suffix}" in seen_ids:
                suffix += 1
            qid_str = f"{qid_str}_{suffix}"
        seen_ids.add(qid_str)

        q_type = str(q.get("type", "theory")).strip().lower()
        if q_type not in ("theory", "coding"):
            q_type = "theory"

        cleaned.append(
            {
                "question_id": qid_str,
                "question": text,
                "type": q_type,
            }
        )

    if not cleaned:
        raise ValueError("All extracted questions were empty.")
    return cleaned


def document_parser(state: dict[str, Any]) -> dict[str, Any]:
    """Parse uploaded PDF or DOCX into plain text."""
    text = parse_document(state["file_path"])
    return {"assignment": text}


def question_extractor(state: dict[str, Any]) -> dict[str, Any]:
    """Extract and validate structured questions from parsed assignment text."""
    assignment_text = str(state.get("assignment", "")).strip()
    if not assignment_text:
        raise ValueError("Cannot extract questions from an empty document.")

    llm = get_llm(model=SOLVER_GEMINI_MODEL)
    result = retry_transient(
        lambda: llm.with_structured_output(ExtractedQuestions).invoke(
            QUESTION_EXTRACTION_PROMPT + "\n\n" + assignment_text
        )
    )
    if result is None:
        raise ValueError("Question extraction returned an empty response.")

    raw_questions = [q.model_dump() for q in result.questions]
    validated = validate_extracted_questions(raw_questions)
    return {"questions": validated}


def orchestrator(state: dict[str, Any]) -> list[Send]:
    """Fan out each extracted question to either coder or research_theory."""
    sends: list[Send] = []
    for question in state["questions"]:
        destination = "coder" if question["type"] == "coding" else "research_theory"
        sends.append(Send(destination, question))
    return sends


def _extract_response_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                parts.append(str(item.get("text", "")))
            else:
                parts.append(str(item))
        return "\n".join(parts).strip()
    return str(content or "").strip()


def research_theory(state: dict[str, Any]) -> dict[str, Any]:
    """Generate a structured academic answer for a theory question."""
    qid = state["question_id"]
    question_text = state["question"]
    try:
        llm = get_llm(model=SOLVER_GEMINI_MODEL)
        response = retry_transient(
            lambda: llm.invoke(THEORY_PROMPT.format(question=question_text))
        )
        answer_text = _extract_response_text(getattr(response, "content", ""))
        if not answer_text:
            raise ValueError("Theory solver returned an empty answer.")
        return {
            "theory_answers": [
                {
                    "question_id": qid,
                    "question": question_text,
                    "type": "theory",
                    "answer": answer_text,
                }
            ]
        }
    except Exception as exc:
        logger.exception("Theory solver failed for question %s", qid)
        return {
            "theory_answers": [
                {
                    "question_id": qid,
                    "question": question_text,
                    "type": "theory",
                    "error": str(exc),
                }
            ]
        }


def coder(state: dict[str, Any]) -> dict[str, Any]:
    """Generate a complete, runnable code solution for a coding question."""
    qid = state["question_id"]
    question_text = state["question"]
    try:
        llm = get_llm(model=SOLVER_GEMINI_MODEL)
        result = retry_transient(
            lambda: llm.with_structured_output(CodeOutput).invoke(
                CODING_PROMPT.format(question=question_text)
            )
        )
        if result is None or not str(result.code).strip():
            raise ValueError("Coder agent returned empty code.")

        approach = [str(s).strip() for s in result.approach if str(s).strip()]
        if not approach:
            approach = ["Implement the required solution directly."]

        return {
            "code_answers": [
                {
                    "question_id": qid,
                    "question": question_text,
                    "type": "coding",
                    "approach": approach,
                    "language": result.language.strip(),
                    "code": result.code,
                    "explanation": result.explanation.strip(),
                    "time_complexity": result.time_complexity.strip(),
                    "space_complexity": result.space_complexity.strip(),
                }
            ]
        }
    except Exception as exc:
        logger.exception("Coder failed for question %s", qid)
        return {
            "code_answers": [
                {
                    "question_id": qid,
                    "question": question_text,
                    "type": "coding",
                    "error": str(exc),
                }
            ]
        }


def result_aggregator(state: dict[str, Any]) -> dict[str, Any]:
    """Combine all answers in original question order and detect missing items."""
    by_id: dict[str, dict[str, Any]] = {}
    for item in state.get("theory_answers", []):
        by_id[str(item["question_id"])] = dict(item)
    for item in state.get("code_answers", []):
        by_id[str(item["question_id"])] = dict(item)

    original_questions = state.get("questions") or []
    ordered_answers: list[dict[str, Any]] = []

    if original_questions:
        for q in original_questions:
            qid_str = str(q["question_id"])
            if qid_str in by_id:
                ordered_answers.append(by_id[qid_str])
            else:
                ordered_answers.append(
                    {
                        "question_id": q["question_id"],
                        "question": q["question"],
                        "type": q.get("type", "theory"),
                        "error": "No answer was returned for this question.",
                    }
                )
    else:
        ordered_answers = sorted(
            by_id.values(), key=lambda item: _natural_question_key(item["question_id"])
        )

    return {"final_answers": ordered_answers}


def docx_generator_node(state: dict[str, Any]) -> dict[str, Any]:
    """Write the aggregated solutions to a unique DOCX file."""
    metadata = state.get("metadata") or {}
    assignment_id = str(metadata.get("assignment_id", "assignment"))
    output_file = build_output_docx_path(assignment_id)
    generate_docx(state["final_answers"], output_file, metadata=metadata)
    return {"output_file": str(output_file)}
