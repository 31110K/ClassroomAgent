# backend/agents/solver/docx_generator.py

from docx import Document


def generate_docx(
    answers,
    output_file
):

    doc = Document()

    doc.add_heading(
        "Assignment Solution",
        level=1
    )

    for answer in answers:

        doc.add_heading(
            f"Question {answer['question_id']}",
            level=2
        )

        doc.add_paragraph(
            answer["question"]
        )

        # =====================================
        # THEORY QUESTION
        # =====================================

        if "answer" in answer:

            doc.add_heading(
                "Answer",
                level=3
            )

            doc.add_paragraph(
                answer["answer"]
            )

        # =====================================
        # CODING QUESTION
        # =====================================

        else:

            # ------------------
            # Approach
            # ------------------

            doc.add_heading(
                "Approach",
                level=3
            )

            for step in answer["approach"]:

                doc.add_paragraph(
                    step,
                    style="List Bullet"
                )

            # ------------------
            # Language
            # ------------------

            doc.add_heading(
                "Language",
                level=3
            )

            doc.add_paragraph(
                answer["language"]
            )

            # ------------------
            # Code
            # ------------------

            doc.add_heading(
                "Code",
                level=3
            )

            code_para = doc.add_paragraph()

            run = code_para.add_run(
                answer["code"]
            )

            run.font.name = (
                "Courier New"
            )

            # ------------------
            # Explanation
            # ------------------

            doc.add_heading(
                "Explanation",
                level=3
            )

            doc.add_paragraph(
                answer["explanation"]
            )

            # ------------------
            # Complexity
            # ------------------

            doc.add_heading(
                "Complexity Analysis",
                level=3
            )

            doc.add_paragraph(
                f"Time Complexity: "
                f"{answer['time_complexity']}"
            )

            doc.add_paragraph(
                f"Space Complexity: "
                f"{answer['space_complexity']}"
            )

    # =====================================
    # SAVE DOCX
    # =====================================

    doc.save(
        output_file
    )

    return output_file