from pydantic import BaseModel, Field
from typing import List, Literal


class Resource(BaseModel):

    title: str

    why_useful: str


class Evaluator(BaseModel):

    risk_score: float = Field(
        description="Risk score from 0 to 1"
    )

    priority: Literal[
        "low",
        "medium",
        "high"
    ]


class PlannerTask(BaseModel):

    title: str

    description: str

    estimated_minutes: int

    priority: Literal[
        "low",
        "medium",
        "high"
    ]


class PlannerOutput(BaseModel):

    tasks: List[PlannerTask]


class ResearchOutput(BaseModel):

    topics: List[str]

    resources: List[Resource]

    implementation_steps: List[str]