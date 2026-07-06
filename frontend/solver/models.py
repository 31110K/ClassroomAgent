# backend/solver/models.py

from typing import (
    List,
    Literal,
    Annotated,
    TypedDict
)

from pydantic import BaseModel

import operator


# =====================================================
# METADATA
# =====================================================

class MetaData(BaseModel):

    course: str

    assignment_title: str

    source_file: str


# =====================================================
# QUESTION
# =====================================================

class Question(BaseModel):

    question_id: int

    question: str

    type: Literal[
        "theory",
        "coding"
    ]


# =====================================================
# THEORY ANSWER
# =====================================================

class TheoryAnswer(BaseModel):

    question_id: int

    question: str

    answer: str


# =====================================================
# CODE ANSWER
# =====================================================

class CodeAnswer(BaseModel):

    question_id: int

    question: str

    approach: List[str]

    language: str

    code: str

    explanation: str

    time_complexity: str

    space_complexity: str


# =====================================================
# EXTRACTION OUTPUT
# =====================================================

class ExtractedQuestions(BaseModel):

    questions: List[Question]


# =====================================================
# CODER OUTPUT
# =====================================================

class CodeOutput(BaseModel):

    approach: List[str]

    language: str

    code: str

    explanation: str

    time_complexity: str

    space_complexity: str


# =====================================================
# SOLVER STATE
# =====================================================

class SolverState(TypedDict):

    # input
    file_path: str

    metadata: dict

    # parsed document text
    assignment: str

    # extracted questions
    questions: List[dict]

    # map-reduce outputs
    theory_answers: Annotated[
        List[dict],
        operator.add
    ]

    code_answers: Annotated[
        List[dict],
        operator.add
    ]

    # aggregated structured answers
    final_answers: List[dict]

    # generated output
    output_file: str