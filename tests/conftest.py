"""Shared pytest fixtures for ClassroomAgent tests."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def temp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Provide an isolated temporary SQLite database for each test."""
    db_file = tmp_path / "test_assignments.db"
    monkeypatch.setenv("CLASSROOM_AGENT_DB_PATH", str(db_file))
    monkeypatch.setenv("CLASSROOM_AGENT_DEMO_MODE", "false")
    import config

    monkeypatch.setattr(config, "DB_PATH", db_file)
    return db_file
