"""Pydantic and TypedDict models for the Assignment Solver LangGraph."""

from __future__ import annotations

import operator
from typing import Annotated, List, Literal, Optional, TypedDict, Union

from pydantic import BaseModel, Field


class MetaData(BaseModel):
    assignment_id: str = "assignment"
    course: str = "Course"
    assignment_title: str = "Assignment Solution"
    source_file: str = ""


class Question(BaseModel):
    question_id: Union[int, str]
    question: str = Field(min_length=1)
    type: Literal["theory", "coding"]


class ExtractedQuestions(BaseModel):
    questions: List[Question]


class CodeOutput(BaseModel):
    approach: List[str]
    language: str = Field(min_length=1)
    code: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    time_complexity: str = Field(min_length=1)
    space_complexity: str = Field(min_length=1)


class SolverState(TypedDict, total=False):
    file_path: str
    metadata: dict
    assignment: str
    questions: List[dict]
    theory_answers: Annotated[List[dict], operator.add]
    code_answers: Annotated[List[dict], operator.add]
    final_answers: List[dict]
    output_file: str
    error: Optional[str]
