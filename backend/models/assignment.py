from typing import (
    TypedDict,
    List,
    Optional,
    Literal
)


class Assignment(TypedDict):
    assignment_id: str
    course_name: str
    title: str
    description: str
    deadline: str
    classroom_link: str


class Task(TypedDict):
    title: str
    description: str
    estimated_minutes: int
    priority: Literal[
        "low",
        "medium",
        "high"
    ]


class Plan(TypedDict):
    tasks: List[Task]


class Resource(TypedDict):
    title: str
    why_useful: str


class ResearchReport(TypedDict):
    topics: List[str]
    resources: List[Resource]
    implementation_steps: List[str]


class AcademicState(TypedDict):

    assignment: Assignment

    is_document_uploaded: bool

    risk_score: float

    priority: Literal[
        "low",
        "medium",
        "high"
    ]

    report: Optional[
        ResearchReport
    ]

    plan: Optional[
        Plan
    ]

    saved: bool