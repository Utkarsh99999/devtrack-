from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import anyio
from jose import JWTError, jwt
from pwdlib import PasswordHash

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError

# Argon2id password hasher (OWASP recommended)
_password_hasher = PasswordHash.recommended()


def _hash_password_sync(password: str) -> str:
    return _password_hasher.hash(password)


def _verify_password_sync(password: str, password_hash: str) -> bool:
    return _password_hasher.verify(password, password_hash)


async def hash_password(password: str) -> str:
    """Offload CPU-bound Argon2 hashing to a worker thread so asyncio isn't blocked."""
    return await anyio.to_thread.run_sync(_hash_password_sync, password)


async def verify_password(password: str, password_hash: str) -> bool:
    """Offload CPU-bound Argon2 verification to a worker thread."""
    return await anyio.to_thread.run_sync(_verify_password_sync, password, password_hash)


def create_access_token(
    subject: uuid.UUID | str,
    *,
    extra_claims: dict[str, Any] | None = None,
    expires_minutes: int | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return `(token, expires_in_seconds)`."""
    settings = get_settings()
    ttl_minutes = expires_minutes or settings.access_token_expire_minutes
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=ttl_minutes)

    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": uuid.uuid4().hex,
    }
    if extra_claims:
        payload.update(extra_claims)

    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    return token, ttl_minutes * 60


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token; raises UnauthorizedError on failure."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise UnauthorizedError(
            "Invalid or expired access token.", error_code="INVALID_TOKEN"
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Invalid token type.", error_code="INVALID_TOKEN")
    return payload


def generate_opaque_token(num_bytes: int = 48) -> str:
    """Generate a cryptographically random opaque token (for refresh/invite/reset)."""
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    """Store SHA-256 hashes of opaque tokens in DB/Redis so leaks can't be replayed."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
