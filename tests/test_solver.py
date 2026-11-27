"""Tests for assignment solver: parsing, upload validation, aggregation, and DOCX."""

from __future__ import annotations

from pathlib import Path

from docx import Document
import fitz
import pytest

from backend.solver.docx_generator import generate_docx
from backend.solver.file_manager import FileValidationError, save_uploaded_file, validate_upload
from backend.solver.nodes import result_aggregator, validate_extracted_questions
from backend.solver.parser import DocumentParseError, parse_document


def test_parse_multipage_pdf_and_detect_empty_pdf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "1. Explain virtual memory.")
    p2 = doc.new_page()
    p2.insert_text((72, 72), "2. Implement LRU cache.")
    doc.save(str(pdf_path))
    doc.close()

    text = parse_document(pdf_path)
    assert "Explain virtual memory" in text
    assert "Implement LRU cache" in text

    empty_pdf = tmp_path / "scanned.pdf"
    doc2 = fitz.open()
    doc2.new_page()
    doc2.save(str(empty_pdf))
    doc2.close()

    with pytest.raises(DocumentParseError, match="No selectable text"):
        parse_document(empty_pdf)


def test_parse_docx_including_tables_and_corrupted(tmp_path: Path) -> None:
    docx_path = tmp_path / "sample.docx"
    doc = Document()
    doc.add_paragraph("1. Define normalization.")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "2."
    table.cell(0, 1).text = "Write a SQL JOIN query."
    doc.save(str(docx_path))

    text = parse_document(docx_path)
    assert "Define normalization" in text
    assert "Write a SQL JOIN query" in text

    corrupt = tmp_path / "corrupt.docx"
    corrupt.write_bytes(b"not a valid zip docx")
    with pytest.raises(DocumentParseError, match="Corrupted or invalid DOCX"):
        parse_document(corrupt)


def test_upload_validation_and_path_traversal(tmp_path: Path) -> None:
    with pytest.raises(FileValidationError, match="Unsupported file type"):
        validate_upload("malware.exe", b"123")

    with pytest.raises(FileValidationError, match="empty"):
        validate_upload("empty.pdf", b"")

    saved = save_uploaded_file(
        "assign_1",
        "../../etc/passwd/../../../homework.pdf",
        b"%PDF-1.4 sample",
        uploads_root=tmp_path,
    )
    assert saved.parent == (tmp_path / "assign_1").resolve()
    assert saved.suffix == ".pdf"
    assert saved.exists()


def test_question_extraction_validation_and_aggregator() -> None:
    validated = validate_extracted_questions(
        [
            {"question_id": "1", "question": "Explain BFS.", "type": "theory"},
            {"question_id": "1", "question": "Implement DFS.", "type": "coding"},
        ]
    )
    assert validated[0]["question_id"] == "1"
    assert validated[1]["question_id"] == "1_2"

    agg = result_aggregator(
        {
            "questions": validated,
            "theory_answers": [
                {"question_id": "1", "question": "Explain BFS.", "type": "theory", "answer": "BFS uses a queue."}
            ],
            "code_answers": [],
        }
    )
    assert len(agg["final_answers"]) == 2
    assert agg["final_answers"][0]["question_id"] == "1"
    assert "error" in agg["final_answers"][1]


def test_docx_generation_creates_readable_file(tmp_path: Path) -> None:
    out = tmp_path / "solution.docx"
    answers = [
        {
            "question_id": "1",
            "question": "Explain BFS.",
            "type": "theory",
            "answer": "BFS explores neighbors level by level.",
        },
        {
            "question_id": "2",
            "question": "Write a Python function to add two numbers.",
            "type": "coding",
            "approach": ["Take two inputs", "Return their sum"],
            "language": "Python",
            "code": "def add(a: int, b: int) -> int:\n    return a + b",
            "explanation": "Uses the + operator.",
            "time_complexity": "O(1)",
            "space_complexity": "O(1)",
        },
    ]
    result_path = generate_docx(
        answers,
        out,
        metadata={"assignment_title": "HW 1", "course": "CS 101"},
    )
    assert Path(result_path).exists()
    doc = Document(result_path)
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "HW 1" in full_text
    assert "Course: CS 101" in full_text
    assert "Take two inputs" in full_text
    assert "def add(a: int, b: int) -> int:" in full_text
