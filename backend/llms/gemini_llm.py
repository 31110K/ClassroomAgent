"""Centralized Gemini LLM factory and transient retry helper."""

from __future__ import annotations

import logging
import os
import time
from typing import Callable, TypeVar

from langchain_google_genai import ChatGoogleGenerativeAI

from config import GEMINI_MODEL, GOOGLE_API_KEY

logger = logging.getLogger(__name__)
T = TypeVar("T")


class LLMConfigurationError(RuntimeError):
    """Raised when Gemini API credentials are missing or invalid."""


def get_llm(
    model: str | None = None,
    temperature: float = 0.2,
) -> ChatGoogleGenerativeAI:
    """Create a configured ChatGoogleGenerativeAI instance."""
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or GOOGLE_API_KEY
    if not api_key:
        raise LLMConfigurationError(
            "GOOGLE_API_KEY is not set. Add it to your .env file or environment variables."
        )
    return ChatGoogleGenerativeAI(
        model=model or GEMINI_MODEL,
        google_api_key=api_key,
        temperature=temperature,
    )


def is_transient_error(exc: Exception) -> bool:
    """Return True if an exception looks like a transient rate-limit or network error."""
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)):
        return True
    msg = str(exc).lower()
    transient_markers = (
        "429",
        "rate limit",
        "resource exhausted",
        "quota",
        "temporarily unavailable",
        "timeout",
        "timed out",
        "503",
        "502",
        "500",
        "connection reset",
    )
    return any(marker in msg for marker in transient_markers)


def retry_transient(
    fn: Callable[[], T],
    *,
    max_retries: int = 2,
    base_delay: float = 1.0,
) -> T:
    """Retry a callable only on transient errors with exponential backoff."""
    attempt = 0
    while True:
        try:
            return fn()
        except Exception as exc:
            if attempt >= max_retries or not is_transient_error(exc):
                raise
            delay = base_delay * (2**attempt)
            logger.warning(
                "Transient error on attempt %d/%d (%s). Retrying in %.1fs...",
                attempt + 1,
                max_retries + 1,
                type(exc).__name__,
                delay,
            )
            time.sleep(delay)
            attempt += 1
