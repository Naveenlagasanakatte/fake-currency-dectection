"""Single-user API-key access control."""

import secrets

from fastapi import Header

from app.core.config import settings
from app.core.exceptions import AppError


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if not settings.auth_enabled:
        return
    if not settings.api_key:
        raise AppError(
            "API key is not configured. Set API_KEY in the server environment.",
            503,
        )
    if not x_api_key or not secrets.compare_digest(x_api_key, settings.api_key):
        raise AppError("A valid API key is required.", 401)
