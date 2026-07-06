# backend/solver/parser.py

import fitz

from docx import Document


def read_pdf(path):

    doc = fitz.open(path)

    text = ""

    for page in doc:

        text += page.get_text()

    return text


def read_docx(path):

    doc = Document(path)

    return "\n".join(
        para.text
        for para in doc.paragraphs
    )


def parse_document(path):

    if path.endswith(".pdf"):

        return read_pdf(path)

    if path.endswith(".docx"):

        return read_docx(path)

    raise ValueError(
        "Unsupported file format"
    )