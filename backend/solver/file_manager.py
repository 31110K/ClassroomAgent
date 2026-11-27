"""Safe file upload validation, storage, and temporary file cleanup."""

from __future__ import annotations

from pathlib import Path
import re
import uuid

from config import (
    ALLOWED_UPLOAD_EXTENSIONS,
    MAX_UPLOAD_SIZE_BYTES,
    OUTPUTS_DIR,
    UPLOADS_DIR,
)

_SAFE_CHAR_RE = re.compile(r"[^A-Za-z0-9._-]+")


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


def sanitize_identifier(value: str, fallback: str = "assignment") -> str:
    """Sanitize an identifier for safe single-segment directory/file naming."""
    cleaned = _SAFE_CHAR_RE.sub("_", str(value or "").strip()).strip("._")
    return cleaned or fallback


def validate_upload(filename: str, data: bytes) -> tuple[str, str]:
    """Validate uploaded filename, extension, and byte size.

    Returns (sanitized_stem, lowercase_extension).
    """
    if not filename or not isinstance(filename, str):
        raise FileValidationError("Uploaded file must have a valid filename.")

    base_name = Path(filename).name
    if not base_name or base_name in {".", ".."}:
        raise FileValidationError("Invalid filename.")

    ext = Path(base_name).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported file type '{ext}'. Allowed types: {', '.join(ALLOWED_UPLOAD_EXTENSIONS)}."
        )

    if not data:
        raise FileValidationError("Uploaded file is empty.")

    if len(data) > MAX_UPLOAD_SIZE_BYTES:
        max_mb = MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
        raise FileValidationError(
            f"Uploaded file exceeds maximum allowed size of {max_mb} MB."
        )

    stem = sanitize_identifier(Path(base_name).stem, fallback="document")[:80]
    return stem, ext


def save_uploaded_file(
    assignment_id: str,
    filename: str,
    data: bytes,
    uploads_root: Path | None = None,
) -> Path:
    """Safely save an uploaded file using a unique, traversal-proof path."""
    stem, ext = validate_upload(filename, data)
    root = (uploads_root or UPLOADS_DIR).resolve()
    safe_id = sanitize_identifier(assignment_id)
    target_dir = (root / safe_id).resolve()

    if not target_dir.is_relative_to(root):
        raise FileValidationError("Invalid assignment upload directory.")

    target_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex[:10]}_{stem}{ext}"
    target_path = (target_dir / unique_name).resolve()

    if not target_path.is_relative_to(target_dir):
        raise FileValidationError("Resolved upload path escapes target directory.")

    target_path.write_bytes(data)
    return target_path


def build_output_docx_path(
    assignment_id: str,
    outputs_root: Path | None = None,
) -> Path:
    """Create a unique, safe output path for a generated solution DOCX."""
    from datetime import datetime, timezone

    root = (outputs_root or OUTPUTS_DIR).resolve()
    root.mkdir(parents=True, exist_ok=True)
    safe_id = sanitize_identifier(assignment_id)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    unique_suffix = uuid.uuid4().hex[:6]
    return (root / f"{safe_id}_{timestamp}_{unique_suffix}_solution.docx").resolve()


def cleanup_temp_file(path: str | Path | None) -> None:
    """Safely remove a temporary file if it exists."""
    if not path:
        return
    try:
        p = Path(path)
        if p.exists() and p.is_file():
            p.unlink()
    except OSError:
        pass
