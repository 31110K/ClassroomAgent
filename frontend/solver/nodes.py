from pathlib import Path
import sys
from datetime import datetime

ROOT_DIR = Path(__file__).resolve().parents[2]

sys.path.append(str(ROOT_DIR))

import os

from typing import List

from pydantic import BaseModel

from langgraph.types import Send

from langchain_google_genai import (
    ChatGoogleGenerativeAI
)

from parser import parse_document

from prompts import (
    QUESTION_EXTRACTION_PROMPT,
    THEORY_PROMPT,
    CODING_PROMPT
)

from models import (
    ExtractedQuestions
)

from docx_generator import (
    generate_docx
)


# =====================================================
# LLM
# =====================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    google_api_key=os.getenv("GOOGLE_API_KEY")
)


# =====================================================
# DOCUMENT PARSER
# =====================================================

def document_parser(state):

    text = parse_document(
        state["file_path"]
    )

    return {
        "assignment": text
    }


# =====================================================
# QUESTION EXTRACTOR
# =====================================================

def question_extractor(state):

    result = (
        llm
        .with_structured_output(
            ExtractedQuestions
        )
        .invoke(
            QUESTION_EXTRACTION_PROMPT
            + "\n\n"
            + state["assignment"]
        )
    )

    return {

        "questions": [

            question.model_dump()

            for question in result.questions
        ]
    }


# =====================================================
# ORCHESTRATOR
# =====================================================

def orchestrator(state):

    sends = []

    for question in state["questions"]:

        destination = (
            "coder"
            if question["type"] == "coding"
            else "research_theory"
        )

        sends.append(
            Send(
                destination,
                question
            )
        )

    return sends


# =====================================================
# THEORY AGENT
# =====================================================

def research_theory(state):

    response = llm.invoke(

        THEORY_PROMPT.format(

            question=state["question"]
        )
    )

    # ==================================
    # Extract text safely
    # ==================================

    answer_text = ""

    if isinstance(
        response.content,
        str
    ):

        answer_text = (
            response.content
        )

    elif isinstance(
        response.content,
        list
    ):

        for item in response.content:

            if isinstance(
                item,
                dict
            ):

                answer_text += (
                    item.get(
                        "text",
                        ""
                    )
                    + "\n"
                )

            else:

                answer_text += (
                    str(item)
                    + "\n"
                )

    else:

        answer_text = str(
            response.content
        )

    return {

        "theory_answers": [

            {

                "question_id":
                    state["question_id"],

                "question":
                    state["question"],

                "answer":
                    answer_text.strip()
            }

        ]
    }




# =====================================================
# CODE OUTPUT SCHEMA
# =====================================================

class CodeOutput(BaseModel):

    approach: List[str]

    language: str

    code: str

    explanation: str

    time_complexity: str

    space_complexity: str


# =====================================================
# CODE AGENT
# =====================================================

def coder(state):

    result = (

        llm

        .with_structured_output(
            CodeOutput
        )

        .invoke(

            CODING_PROMPT.format(

                question=state["question"]
            )
        )
    )

    return {

        "code_answers": [

            {

                "question_id":
                    state["question_id"],

                "question":
                    state["question"],

                "approach":
                    result.approach,

                "language":
                    result.language,

                "code":
                    result.code,

                "explanation":
                    result.explanation,

                "time_complexity":
                    result.time_complexity,

                "space_complexity":
                    result.space_complexity
            }

        ]
    }


# =====================================================
# RESULT AGGREGATOR
# =====================================================

import json


def result_aggregator(state):

    answers = []

    answers.extend(
        state.get(
            "theory_answers",
            []
        )
    )

    answers.extend(
        state.get(
            "code_answers",
            []
        )
    )

    answers.sort(
        key=lambda x:
        x["question_id"]
    )

    # =====================================
    # Convert any dict/list values to text
    # =====================================

    for answer in answers:

        for key, value in answer.items():

            if isinstance(
                value,
                (dict, list)
            ):

                answer[key] = json.dumps(
                    value,
                    indent=2
                )

            elif value is None:

                answer[key] = ""

            elif not isinstance(
                value,
                str
            ) and key not in [
                "question_id"
            ]:

                answer[key] = str(
                    value
                )

    print("\n========== FINAL ANSWERS ==========\n")

    for answer in answers:

        print(
            answer["question_id"],
            {
                k: type(v).__name__
                for k, v in answer.items()
            }
        )

    return {

        "final_answers":
            answers
    }




# =====================================================
# DOCX GENERATOR
# =====================================================

def docx_generator_node(state):

    output_dir = ROOT_DIR / "outputs"

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    assignment_id = (
        state
        .get("metadata", {})
        .get("assignment_id", "assignment")
    )

    safe_assignment_id = "".join(
        char
        if char.isalnum() or char in ("-", "_")
        else "_"
        for char in str(assignment_id)
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    output_file = (
        output_dir
        / f"{safe_assignment_id}_{timestamp}_solution.docx"
    )

    generate_docx(
        state["final_answers"],
        str(output_file)
    )

    return {

        "output_file":
            str(output_file)
    }
