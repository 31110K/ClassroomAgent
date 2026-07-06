import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.schema import ResearchOutput
from llms.gemini_llm import llm

def research_agent(state):

    assignment = state["assignment"]

    prompt = f"""
You are an Academic Research Assistant.

DO NOT solve the assignment.

Assignment:

Course:
{assignment['course_name']}

Title:
{assignment['title']}

Description:
{assignment['description']}

Generate:

1. Topics

2. Resources

For every resource provide:

- title
- why_useful

3. Implementation Steps

Focus on helping the student
understand how to approach
the assignment.

Return structured output only.
"""

    result = (
        llm
        .with_structured_output(
            ResearchOutput
        )
        .invoke(prompt)
    )

    return {
        "report":
            result.model_dump()
    }