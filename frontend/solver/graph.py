# backend/solver/graph.py
from langgraph.graph import (
    StateGraph,
    START,
    END
)

from models import (
    SolverState
)

from nodes import *


builder = StateGraph(
    SolverState
)

builder.add_node(
    "document_parser",
    document_parser
)

builder.add_node(
    "question_extractor",
    question_extractor
)


builder.add_node(
    "research_theory",
    research_theory
)

builder.add_node(
    "coder",
    coder
)

builder.add_node(
    "result_aggregator",
    result_aggregator
)

builder.add_node(
    "docx_generator",
    docx_generator_node
)

builder.add_edge(
    START,
    "document_parser"
)

builder.add_edge(
    "document_parser",
    "question_extractor"
)

builder.add_conditional_edges(
    "question_extractor",
    orchestrator
)


builder.add_edge(
    "research_theory",
    "result_aggregator"
)

builder.add_edge(
    "coder",
    "result_aggregator"
)

builder.add_edge(
    "result_aggregator",
    "docx_generator"
)

builder.add_edge(
    "docx_generator",
    END
)

solver_graph = builder.compile()