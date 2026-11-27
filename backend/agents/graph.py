"""LangGraph workflow for Risk -> Research -> Planner -> Execution."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from langgraph.graph import END, START, StateGraph

from backend.agents.execution_agent import execution_agent
from backend.agents.planner_agent import planner_agent
from backend.agents.research_agent import research_agent
from backend.agents.risk_agent import risk_agent
from backend.models.assignment import AcademicState


def _route_if_ok(next_node: str):
    def _router(state: AcademicState) -> str:
        return END if state.get("error") else next_node

    return _router


graph = StateGraph(AcademicState)

graph.add_node("risk_agent", risk_agent)
graph.add_node("research_agent", research_agent)
graph.add_node("planner_agent", planner_agent)
graph.add_node("execution_agent", execution_agent)

graph.add_edge(START, "risk_agent")
graph.add_conditional_edges(
    "risk_agent",
    _route_if_ok("research_agent"),
    {"research_agent": "research_agent", END: END},
)
graph.add_conditional_edges(
    "research_agent",
    _route_if_ok("planner_agent"),
    {"planner_agent": "planner_agent", END: END},
)
graph.add_conditional_edges(
    "planner_agent",
    _route_if_ok("execution_agent"),
    {"execution_agent": "execution_agent", END: END},
)
graph.add_edge("execution_agent", END)

academic_graph = graph.compile()
