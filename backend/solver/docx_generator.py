"""Professional DOCX generator for assignment solutions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


def _add_page_number_to_footer(section) -> None:
    """Insert a centered 'Page X' field into the document footer."""
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = 1  # WD_ALIGN_PARAGRAPH.CENTER
    run_label = paragraph.add_run("Page ")
    run_label.font.size = Pt(9)
    run_label.font.color.rgb = RGBColor(100, 110, 125)

    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")

    run_page = paragraph.add_run()
    run_page.font.size = Pt(9)
    run_page.font.color.rgb = RGBColor(100, 110, 125)
    run_page._r.append(fld_char_begin)
    run_page._r.append(instr_text)
    run_page._r.append(fld_char_end)


def _shade_paragraph(paragraph, fill_hex: str = "F4F6F8") -> None:
    """Apply subtle background shading to a code block paragraph."""
    p_pr = paragraph._p.get_or_add_pPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    p_pr.append(shd)


def _add_multiline_paragraphs(doc: Document, text: str) -> None:
    """Write multi-paragraph text cleanly without collapsing blank lines."""
    blocks = [blk.strip() for blk in str(text or "").split("\n\n") if blk.strip()]
    if not blocks:
        doc.add_paragraph("No content provided.")
        return
    for block in blocks:
        para = doc.add_paragraph(block)
        para.paragraph_format.space_after = Pt(6)


def generate_docx(
    answers: list[dict[str, Any]],
    output_file: str | Path,
    metadata: dict[str, Any] | None = None,
) -> str:
    """Generate a formatted, readable DOCX document from aggregated answers."""
    meta = metadata or {}
    title = str(meta.get("assignment_title") or "Assignment Solution").strip()
    course = str(meta.get("course") or "").strip()

    doc = Document()

    # Configure page margins and base Normal font
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        _add_page_number_to_footer(section)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    # Document Header
    title_heading = doc.add_heading(title, level=1)
    title_heading.paragraph_format.space_after = Pt(4)

    if course:
        course_para = doc.add_paragraph()
        course_run = course_para.add_run(f"Course: {course}")
        course_run.bold = True
        course_run.font.color.rgb = RGBColor(60, 75, 110)

    gen_para = doc.add_paragraph()
    gen_run = gen_para.add_run(
        f"Generated on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"
    )
    gen_run.font.size = Pt(9.5)
    gen_run.font.color.rgb = RGBColor(110, 115, 125)

    for idx, answer in enumerate(answers):
        if idx > 0 and len(answers) > 1:
            # Keep long multi-question solutions clean
            doc.add_paragraph("")

        q_heading = doc.add_heading(f"Question {answer.get('question_id', idx + 1)}", level=2)
        q_heading.paragraph_format.keep_with_next = True

        q_para = doc.add_paragraph(str(answer.get("question", "")))
        q_para.paragraph_format.space_after = Pt(8)

        if answer.get("error"):
            err_heading = doc.add_heading("Processing Error", level=3)
            err_heading.paragraph_format.keep_with_next = True
            err_para = doc.add_paragraph(
                f"Could not generate solution for this question: {answer['error']}"
            )
            err_para.runs[0].font.color.rgb = RGBColor(180, 40, 40)
            continue

        q_type = answer.get("type") or ("theory" if "answer" in answer else "coding")

        if q_type == "theory" and "answer" in answer:
            ans_heading = doc.add_heading("Answer", level=3)
            ans_heading.paragraph_format.keep_with_next = True
            _add_multiline_paragraphs(doc, str(answer.get("answer", "")))
        else:
            app_heading = doc.add_heading("Approach", level=3)
            app_heading.paragraph_format.keep_with_next = True
            approach = answer.get("approach") or []
            if isinstance(approach, str):
                approach = [line.strip() for line in approach.splitlines() if line.strip()]
            for step in approach:
                doc.add_paragraph(str(step), style="List Bullet")

            lang_heading = doc.add_heading("Language", level=3)
            lang_heading.paragraph_format.keep_with_next = True
            doc.add_paragraph(str(answer.get("language", "Not specified")))

            code_heading = doc.add_heading("Code", level=3)
            code_heading.paragraph_format.keep_with_next = True
            code_para = doc.add_paragraph()
            code_para.paragraph_format.left_indent = Inches(0.2)
            code_para.paragraph_format.right_indent = Inches(0.2)
            _shade_paragraph(code_para)
            code_run = code_para.add_run(str(answer.get("code", "")).rstrip())
            code_run.font.name = "Courier New"
            code_run.font.size = Pt(9.5)

            exp_heading = doc.add_heading("Explanation", level=3)
            exp_heading.paragraph_format.keep_with_next = True
            _add_multiline_paragraphs(doc, str(answer.get("explanation", "")))

            comp_heading = doc.add_heading("Complexity Analysis", level=3)
            comp_heading.paragraph_format.keep_with_next = True
            doc.add_paragraph(
                f"Time Complexity: {answer.get('time_complexity', 'N/A')}"
            )
            doc.add_paragraph(
                f"Space Complexity: {answer.get('space_complexity', 'N/A')}"
            )

    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return str(out_path)
