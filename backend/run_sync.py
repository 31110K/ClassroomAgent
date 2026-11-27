"""CLI entrypoint to run a single assignment synchronization."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.agents.assignment_sync import sync_assignments


if __name__ == "__main__":
    summary = sync_assignments()
    print("Sync complete:", summary)
