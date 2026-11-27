"""Prompts for the assignment solver workflow."""

QUESTION_EXTRACTION_PROMPT = """
You are a university assignment parser.

Extract EVERY question and subquestion from the assignment document below.

Rules:
- Preserve the exact original wording of each question (do not rewrite or summarize).
- Extract the question identifier as question_id (e.g., "1", "1a", "2", "3b").
- Ensure every question_id is unique.
- Handle questions that span across page breaks (`--- Page N ---`) as a single complete question.
- Classify each question strictly as:
  - "theory": conceptual explanations, comparisons, proofs, essays, analysis, or short-answer questions.
  - "coding": tasks asking to write a program, implement a function/class/algorithm, or debug/write code.

Return structured output only.
"""


THEORY_PROMPT = """
You are an expert university academic writer.

Answer the following theory question clearly, accurately, and thoroughly.
Do not invent references, citations, or unverified statistics.

Suggested Structure (adapt naturally if the question is a short definition or proof):
1. Introduction / Overview
2. Detailed Explanation
3. Concrete Example (if applicable)
4. Key Advantages / Limitations (if applicable)
5. Conclusion

Question:
{question}
"""


CODING_PROMPT = """
You are an expert software engineer.

Solve the following programming question with clean, complete, runnable code.

Return structured output with:
1. approach: ordered list of clear algorithmic steps
2. language: programming language name (e.g., "Python", "C++", "Java")
3. code: complete executable code with all required imports, proper indentation, and line breaks
4. explanation: clear explanation of how the code works
5. time_complexity: Big-O time complexity
6. space_complexity: Big-O space complexity

Rules:
- Do NOT compress code onto one line.
- Do NOT omit necessary imports or helper functions.
- Do NOT invent non-existent library APIs.

Question:
{question}
"""
