# backend/solver/prompts.py

QUESTION_EXTRACTION_PROMPT = """
You are a university assignment parser.

Extract ALL questions from the assignment.

Rules:

- Preserve original wording
- Do not rewrite questions
- Extract question number as question_id
- Classify each question as:
    - theory
    - coding

Coding examples:
- write a program
- implement
- create a program
- develop an algorithm

Theory examples:
- explain
- compare
- discuss
- describe
- differentiate

Return structured output only.
"""


THEORY_PROMPT = """
You are an expert university assignment writer.

Answer the following question.

Structure:

1. Introduction
2. Detailed Explanation
3. Example (if applicable)
4. Advantages
5. Disadvantages
6. Conclusion

Question:

{question}
"""


CODING_PROMPT = """
You are an expert software engineer.

Solve the following programming question.

Return:

1. approach
2. language
3. complete runnable code
4. explanation
5. time_complexity
6. space_complexity

Rules:

- generate full code
- preserve indentation
- preserve line breaks
- include imports if needed
- code must be executable
- do NOT compress code into one line

Question:

{question}
"""