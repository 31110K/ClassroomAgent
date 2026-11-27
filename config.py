"""Centralized configuration management for ClassroomAgent."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback if python-dotenv is absent
    def load_dotenv(*args, **kwargs):
        return False


PROJECT_ROOT: Path = Path(__file__).resolve().parent
BACKEND_DIR: Path = PROJECT_ROOT / "backend"
FRONTEND_DIR: Path = PROJECT_ROOT / "frontend"
DATABASE_DIR: Path = PROJECT_ROOT / "database"

# Load environment variables from root .env first, then backend/.env without overriding
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(BACKEND_DIR / ".env", override=False)


def _resolve_path(env_var: str, default: Path) -> Path:
    raw = os.getenv(env_var)
    if not raw:
        return default
    p = Path(raw)
    return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()


def is_demo_mode() -> bool:
    """Return True when demo mode is enabled via environment variable."""
    return os.getenv("CLASSROOM_AGENT_DEMO_MODE", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


DB_PATH: Path = _resolve_path("CLASSROOM_AGENT_DB_PATH", DATABASE_DIR / "assignments.db")
DEMO_DB_PATH: Path = _resolve_path(
    "CLASSROOM_AGENT_DEMO_DB_PATH", DATABASE_DIR / "demo_assignments.db"
)


def get_active_db_path() -> Path:
    """Return the active database path (demo DB in demo mode, else user DB)."""
    return DEMO_DB_PATH if is_demo_mode() else DB_PATH


UPLOADS_DIR: Path = _resolve_path("CLASSROOM_AGENT_UPLOADS_DIR", PROJECT_ROOT / "uploads")
OUTPUTS_DIR: Path = _resolve_path("CLASSROOM_AGENT_OUTPUTS_DIR", PROJECT_ROOT / "outputs")

CREDENTIALS_PATH: Path = _resolve_path(
    "GOOGLE_CREDENTIALS_PATH", BACKEND_DIR / "credentials.json"
)
TOKEN_PATH: Path = _resolve_path("GOOGLE_TOKEN_PATH", BACKEND_DIR / "token.json")

GOOGLE_API_KEY: str | None = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
SOLVER_GEMINI_MODEL: str = os.getenv("SOLVER_GEMINI_MODEL", GEMINI_MODEL)

MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_UPLOAD_EXTENSIONS: tuple[str, ...] = (".pdf", ".docx")
