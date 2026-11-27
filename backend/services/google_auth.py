"""Google OAuth2 credential validation, refresh, and API error handling."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Sequence

from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import CREDENTIALS_PATH, TOKEN_PATH

logger = logging.getLogger(__name__)

DEFAULT_SCOPES: tuple[str, ...] = (
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.coursework.me.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
)


class GoogleAuthError(RuntimeError):
    """Raised when Google OAuth credentials are missing, invalid, or expired."""


class GoogleAPIError(RuntimeError):
    """Raised when a Google API request fails due to quota, permission, or network."""


def load_google_credentials(
    scopes: Sequence[str] | None = None,
    token_path: str | Path | None = None,
    credentials_path: str | Path | None = None,
) -> Credentials:
    """Load, validate, and refresh Google OAuth2 user credentials."""
    resolved_token = Path(token_path) if token_path else TOKEN_PATH
    resolved_creds = Path(credentials_path) if credentials_path else CREDENTIALS_PATH

    if not resolved_token.exists():
        hint = (
            f"OAuth token file not found at {resolved_token}. "
            "Run 'python backend/auth_google.py' to generate token.json using your Google OAuth client, "
            "or enable CLASSROOM_AGENT_DEMO_MODE=true in Settings for offline demo mode."
        )
        raise GoogleAuthError(hint)

    try:
        # Load token without forcing requested scopes into refresh_token request,
        # which avoids 'invalid_scope: Bad Request' if requested scopes differ from granted scopes.
        creds = Credentials.from_authorized_user_file(str(resolved_token))
    except Exception as exc:
        raise GoogleAuthError(
            f"Failed to parse OAuth token at {resolved_token}: {exc}. "
            "Run 'python backend/auth_google.py' to re-authorize your Google account."
        ) from exc

    if not creds.valid:
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                try:
                    resolved_token.write_text(creds.to_json(), encoding="utf-8")
                except OSError as write_exc:
                    logger.warning(
                        "Refreshed OAuth token but could not persist to %s: %s",
                        resolved_token,
                        write_exc,
                    )
            except (RefreshError, TransportError, OSError) as exc:
                raise GoogleAuthError(
                    "Google OAuth token expired and automatic refresh failed: "
                    f"{exc}. Please re-authorize by running 'python backend/auth_google.py'."
                ) from exc
        else:
            raise GoogleAuthError(
                f"Google OAuth token at {resolved_token} is invalid or missing a "
                "refresh_token. Run 'python backend/auth_google.py' to re-authorize."
            )

    return creds


def build_google_service(
    service_name: str,
    version: str,
    scopes: Sequence[str] | None = None,
    token_path: str | Path | None = None,
    credentials_path: str | Path | None = None,
):
    """Build an authenticated Google API discovery client."""
    creds = load_google_credentials(
        scopes=scopes,
        token_path=token_path,
        credentials_path=credentials_path,
    )
    try:
        return build(service_name, version, credentials=creds, cache_discovery=False)
    except Exception as exc:
        raise GoogleAPIError(
            f"Failed to build Google {service_name} {version} client: {exc}"
        ) from exc


def handle_google_api_error(exc: Exception, context: str) -> GoogleAPIError:
    """Convert Google API / network exceptions into descriptive GoogleAPIError."""
    if isinstance(exc, HttpError):
        status = getattr(exc.resp, "status", None)
        if status == 401:
            return GoogleAPIError(
                f"{context}: Authentication failed (HTTP 401). "
                "Your Google OAuth token may be revoked; please re-authorize."
            )
        if status in (403, 429):
            return GoogleAPIError(
                f"{context}: Google API quota or permission error (HTTP {status}): {exc}"
            )
        return GoogleAPIError(
            f"{context}: Google API HTTP {status} error: {exc}"
        )
    if isinstance(exc, (TransportError, TimeoutError, OSError)):
        return GoogleAPIError(f"{context}: Network or transport error: {exc}")
    return GoogleAPIError(f"{context}: Unexpected API error: {exc}")
