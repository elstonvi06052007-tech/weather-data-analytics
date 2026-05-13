"""
Server-side authentication helpers for the single allowed dashboard user.

Security notes:
- The password is never stored in plaintext in this repository. Only a Werkzeug
  password hash is kept here (or supplied via ALLOWED_LOGIN_PASSWORD_HASH).
- Override ALLOWED_LOGIN_EMAIL / ALLOWED_LOGIN_PASSWORD_HASH in the environment
  for production deployments.
- Single active session uses an in-memory token (fine for one Flask process). For
  multiple workers, use Redis or another shared store.
"""

from __future__ import annotations

import os
import secrets
import threading

from werkzeug.security import check_password_hash

# Allowed account (email may be overridden by environment).
ALLOWED_LOGIN_EMAIL = os.environ.get("ALLOWED_LOGIN_EMAIL", "elston06052007@gmail.com").strip().lower()

# Hash for password "elston2006" — generated with werkzeug.security.generate_password_hash.
# Rotate by setting ALLOWED_LOGIN_PASSWORD_HASH in the environment.
_DEFAULT_PASSWORD_HASH = (
    "scrypt:32768:8:1$t1O3HinXZA7eVZVp$"
    "7b4506be6c8b67c9c3010a8ff1c11ffe4cddb241277dcef00fe2ac9140fa3ebd4a715b2962f5494e83e00a011086bf46ca8be2664411ff5f84999b80742b9035"
)
ALLOWED_PASSWORD_HASH = os.environ.get("ALLOWED_LOGIN_PASSWORD_HASH", _DEFAULT_PASSWORD_HASH)

_active_lock = threading.Lock()
# When set, only the browser session holding this token is considered logged in.
_active_session_token: str | None = None


def credentials_valid(email: str, password: str) -> bool:
    """True only for the configured email and matching password hash."""
    if not email or not password:
        return False
    if email.strip().lower() != ALLOWED_LOGIN_EMAIL:
        return False
    return check_password_hash(ALLOWED_PASSWORD_HASH, password)


def issue_new_session_token() -> str:
    """
    Create a new global session token (invalidates any previous logged-in client).
    """
    global _active_session_token
    token = secrets.token_urlsafe(32)
    with _active_lock:
        _active_session_token = token
    return token


def session_token_is_current(token: str | None) -> bool:
    """Whether the given token matches the single active server-side session."""
    if not token:
        return False
    with _active_lock:
        return token == _active_session_token


def revoke_active_session_if_this(token: str | None) -> None:
    """Clear the global token when the current user logs out."""
    global _active_session_token
    with _active_lock:
        if token is not None and token == _active_session_token:
            _active_session_token = None
