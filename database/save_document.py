import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "assignments.db"


def save_document(
    assignment_id: str,
    document_path: str
):

    conn = sqlite3.connect(str(DB_PATH))

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignment_documents(
            assignment_id TEXT PRIMARY KEY,
            document_path TEXT,
            uploaded_at TEXT
        )
        """
    )

    conn.execute(
        """
        INSERT OR REPLACE INTO
        assignment_documents(
            assignment_id,
            document_path,
            uploaded_at
        )
        VALUES (?, ?, ?)
        """,
        (
            assignment_id,
            document_path,
            datetime.now().isoformat()
        )
    )

    conn.commit()
    conn.close()
