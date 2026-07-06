import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.schema import PlannerOutput
from llms.gemini_llm import llm

def planner_agent(state):

    assignment = state["assignment"]

    report = state["report"]

    prompt = f"""
You are an Academic Planning Agent.

Assignment:

Course:
{assignment['course_name']}

Title:
{assignment['title']}

Description:
{assignment['description']}

Research Topics:

{report['topics']}

Implementation Steps:

{report['implementation_steps']}

IMPORTANT:

Generate tasks using the
research topics directly.

Bad Example:

Research Recommendation Systems

Good Example:

Study Collaborative Filtering

Study Matrix Factorization

Compare SVD and KNN

Create a detailed plan.

Include:

Learning Tasks
Implementation Tasks
Testing Tasks
Report Tasks

Return structured output only.
"""

    result = (
        llm
        .with_structured_output(
            PlannerOutput
        )
        .invoke(prompt)
    )

    return {
        "plan": {
            "tasks": [
                task.model_dump()
                for task in result.tasks
            ]
        }
    }