"""Google OAuth re-authorization helper for ClassroomAgent.

Run this script to log into your Google Account and generate/refresh backend/token.json
with Google Classroom and Google Calendar access permissions.
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from google_auth_oauthlib.flow import InstalledAppFlow
from config import CREDENTIALS_PATH, TOKEN_PATH

SCOPES = [
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.coursework.me.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def authenticate() -> bool:
    if not CREDENTIALS_PATH.exists():
        print(f"Error: Credentials file not found at: {CREDENTIALS_PATH}")
        print("Please place your OAuth client JSON credentials file at backend/credentials.json.")
        return False

    print("\nStarting Google OAuth authorization flow...")
    print("A browser window will open asking you to sign in with your Google account.\n")

    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
        creds = flow.run_local_server(port=0)

        TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
        print(f"\n[Success] OAuth authorization complete!")
        print(f"Token saved to: {TOKEN_PATH}\n")
        return True
    except Exception as exc:
        print(f"\n[Error] Authorization failed: {exc}")
        return False


if __name__ == "__main__":
    authenticate()
