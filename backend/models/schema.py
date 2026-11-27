"""Pydantic schemas for LangGraph multi-agent outputs."""

from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field


class Resource(BaseModel):
    title: str = Field(min_length=1)
    url: str = Field(default="", description="Direct HTTPS URL to the resource if known")
    source_name: str = Field(default="", description="Publisher or platform name")
    why_useful: str = Field(min_length=1)


class Evaluator(BaseModel):
    risk_score: float = Field(ge=0.0, le=1.0, description="Risk score from 0.0 to 1.0")
    priority: Literal["low", "medium", "high"]


class PlannerTask(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    estimated_minutes: int = Field(ge=5, le=600)
    priority: Literal["low", "medium", "high"]
    category: str = Field(default="general")


class PlannerOutput(BaseModel):
    tasks: List[PlannerTask]


class ResearchOutput(BaseModel):
    topics: List[str]
    resources: List[Resource]
    implementation_steps: List[str]
