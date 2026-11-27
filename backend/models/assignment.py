"""TypedDict state definitions for the academic planning LangGraph."""

from __future__ import annotations

from typing import List, Literal, Optional, TypedDict


class Assignment(TypedDict, total=False):
    assignment_id: str
    course_id: str
    course_name: str
    title: str
    description: str
    deadline: str
    classroom_link: str


class Task(TypedDict):
    title: str
    description: str
    estimated_minutes: int
    priority: Literal["low", "medium", "high"]
    category: str


class Plan(TypedDict):
    tasks: List[Task]


class Resource(TypedDict):
    title: str
    url: str
    source_name: str
    why_useful: str


class ResearchReport(TypedDict):
    topics: List[str]
    resources: List[Resource]
    implementation_steps: List[str]


class AcademicState(TypedDict, total=False):
    assignment: Assignment
    is_document_uploaded: bool
    db_path: Optional[str]
    risk_score: float
    priority: Literal["low", "medium", "high"]
    report: Optional[ResearchReport]
    plan: Optional[Plan]
    saved: bool
    error: Optional[str]
