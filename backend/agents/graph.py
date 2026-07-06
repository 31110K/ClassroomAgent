import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langgraph.graph import StateGraph , START , END
from models.assignment import AcademicState

from agents.risk_agent import risk_agent
from agents.research_agent import research_agent
from agents.planner_agent import planner_agent
from agents.execution_agent import execution_agent


# ==========================================
# BUILD GRAPH
# ==========================================

graph = StateGraph(
    AcademicState
)

# ------------------------------------------
# NODES
# ------------------------------------------

graph.add_node(
    "risk_agent",
    risk_agent
)

graph.add_node(
    "research_agent",
    research_agent
)

graph.add_node(
    "planner_agent",
    planner_agent
)

graph.add_node(
    "execution_agent",
    execution_agent
)

# ------------------------------------------
# EDGES
# ------------------------------------------

graph.add_edge(
    START,
    "risk_agent"
)

graph.add_edge(
    "risk_agent",
    "research_agent"
)

graph.add_edge(
    "research_agent",
    "planner_agent"
)

graph.add_edge(
    "planner_agent",
    "execution_agent"
)

graph.add_edge(
    "execution_agent",
    END
)

# ------------------------------------------
# COMPILE
# ------------------------------------------

academic_graph = graph.compile()