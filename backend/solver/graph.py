"""LangGraph workflow definition for the Assignment Solver."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from langgraph.graph import END, START, StateGraph

from backend.solver.models import SolverState
from backend.solver.nodes import (
    coder,
    document_parser,
    docx_generator_node,
    orchestrator,
    question_extractor,
    research_theory,
    result_aggregator,
)

builder = StateGraph(SolverState)

builder.add_node("document_parser", document_parser)
builder.add_node("question_extractor", question_extractor)
builder.add_node("research_theory", research_theory)
builder.add_node("coder", coder)
builder.add_node("result_aggregator", result_aggregator)
builder.add_node("docx_generator", docx_generator_node)

builder.add_edge(START, "document_parser")
builder.add_edge("document_parser", "question_extractor")
builder.add_conditional_edges("question_extractor", orchestrator)
builder.add_edge("research_theory", "result_aggregator")
builder.add_edge("coder", "result_aggregator")
builder.add_edge("result_aggregator", "docx_generator")
builder.add_edge("docx_generator", END)

solver_graph = builder.compile()
