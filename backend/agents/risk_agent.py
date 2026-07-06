import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llms.gemini_llm import llm
from models.schema import Evaluator
import datetime


def risk_agent(state):

    assignment = state["assignment"]

    deadline = assignment["deadline"]

    days_left = "Unknown"

    try:

        due = datetime.fromisoformat(
            deadline.replace("Z", "+00:00")
        )

        now = datetime.now(
            due.tzinfo
        )

        days_left = (
            due - now
        ).days

    except:
        pass

    prompt = f"""
You are an Academic Risk Assessment Agent.

Assignment:

Course:
{assignment['course_name']}

Title:
{assignment['title']}

Description:
{assignment['description']}

Deadline:
{deadline}

Days Remaining:
{days_left}

Risk Factors:

1. Days remaining

2. Technical complexity

3. Research effort

4. Implementation effort

5. Report effort

Risk Guidelines:

0.0-0.3 Easy

0.3-0.6 Moderate

0.6-0.8 Difficult

0.8-1.0 Critical

Assignments due very soon should
receive significantly higher risk.

Return structured output only.
"""

    result = (
        llm
        .with_structured_output(
            Evaluator
        )
        .invoke(prompt)
    )

    return {
        "risk_score":
            result.risk_score,

        "priority":
            result.priority
    }