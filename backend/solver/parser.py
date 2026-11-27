"""Document parser supporting PDF (with optional OCR fallback) and DOCX."""

from __future__ import annotations

import logging
from pathlib import Path
import zipfile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
import fitz

from config import ALLOWED_UPLOAD_EXTENSIONS, MAX_UPLOAD_SIZE_BYTES

logger = logging.getLogger(__name__)


class DocumentParseError(RuntimeError):
    """Raised when a document cannot be validated or parsed."""


def _ocr_pdf_pages(doc: fitz.Document) -> str:
    """Attempt optional OCR on scanned PDF pages using pytesseract if installed."""
    try:
        import io
        from PIL import Image
        import pytesseract
    except ImportError:
        return ""

    extracted_pages: list[str] = []
    for idx, page in enumerate(doc):
        try:
            pix = page.get_pixmap(dpi=200)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            text = pytesseract.image_to_string(img)
            if text.strip():
                extracted_pages.append(f"--- Page {idx + 1} ---\n{text.strip()}")
        except Exception as exc:
            logger.warning("OCR failed on page %d: %s", idx + 1, exc)
    return "\n\n".join(extracted_pages)


def read_pdf(path: str | Path) -> str:
    """Extract text from a multi-page PDF, with optional OCR fallback for scans."""
    try:
        with fitz.open(str(path)) as doc:
            if doc.page_count == 0:
                raise DocumentParseError("The PDF document contains no pages.")

            pages_text: list[str] = []
            for idx, page in enumerate(doc):
                page_text = page.get_text("text").strip()
                if page_text:
                    pages_text.append(f"--- Page {idx + 1} ---\n{page_text}")

            combined = "\n\n".join(pages_text).strip()
            if not combined:
                ocr_text = _ocr_pdf_pages(doc).strip()
                if ocr_text:
                    return ocr_text
                raise DocumentParseError(
                    "No selectable text was found in this PDF (it may be a scanned "
                    "image PDF). Install pytesseract and Tesseract OCR to process "
                    "scanned PDFs, or upload a text-based PDF/DOCX."
                )
            return combined
    except DocumentParseError:
        raise
    except Exception as exc:
        raise DocumentParseError(f"Failed to read PDF file: {exc}") from exc


def read_docx(path: str | Path) -> str:
    """Extract text from paragraphs and tables of a DOCX document."""
    try:
        doc = Document(str(path))
    except (PackageNotFoundError, zipfile.BadZipFile, OSError, ValueError) as exc:
        raise DocumentParseError(f"Corrupted or invalid DOCX file: {exc}") from exc

    parts: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                parts.append(" | ".join(row_cells))

    combined = "\n".join(parts).strip()
    if not combined:
        raise DocumentParseError("The DOCX document contains no readable text.")
    return combined


def parse_document(path: str | Path) -> str:
    """Validate and extract text from a PDF or DOCX assignment document."""
    file_path = Path(path)
    if not file_path.exists() or not file_path.is_file():
        raise DocumentParseError(f"Document file not found: {file_path}")

    ext = file_path.suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise DocumentParseError(
            f"Unsupported file format '{ext}'. Only PDF and DOCX are supported."
        )

    size = file_path.stat().st_size
    if size == 0:
        raise DocumentParseError("The uploaded document is empty (0 bytes).")
    if size > MAX_UPLOAD_SIZE_BYTES:
        max_mb = MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
        raise DocumentParseError(
            f"Document exceeds maximum allowed size of {max_mb} MB."
        )

    if ext == ".pdf":
        return read_pdf(file_path)
    return read_docx(file_path)
