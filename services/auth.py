"""Authentication service — API key management."""

from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import datetime
from typing import Optional

from database import get_db
from models.api_key import ApiKeyCreateRequest, ApiKeyCreateResponse, ApiKeyInfo

logger = logging.getLogger("mcp_gateway.services.auth")

# API key format: mgw_<64 hex chars>
_KEY_PREFIX = "mgw_"


def generate_api_key() -> str:
    """Generate a cryptographically secure API key."""
    return _KEY_PREFIX + secrets.token_hex(32)


def hash_key(raw_key: str) -> str:
    """SHA-256 hash of an API key for storage."""
    return hashlib.sha256(raw_key.encode()).hexdigest()


async def create_api_key(
    request: ApiKeyCreateRequest,
    default_rpm: int,
    default_rpd: int,
) -> ApiKeyCreateResponse:
    """Create a new API key and persist it. Returns the raw key once."""
    from ulid import ULID

    db = await get_db()
    key_id = str(ULID())
    raw_key = generate_api_key()
    key_hash = hash_key(raw_key)
    key_prefix = raw_key[:12]

    rpm = request.requests_per_minute or default_rpm
    rpd = request.requests_per_day or default_rpd

    await db.execute(
        """
        INSERT INTO api_keys (id, name, key_hash, key_prefix, requests_per_minute, requests_per_day)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (key_id, request.name, key_hash, key_prefix, rpm, rpd),
    )
    await db.commit()

    logger.info("Created API key %s (%s)", key_id, request.name)

    return ApiKeyCreateResponse(
        id=key_id,
        name=request.name,
        key=raw_key,
        requests_per_minute=rpm,
        requests_per_day=rpd,
        created_at=datetime.utcnow(),
    )


async def list_api_keys() -> list[ApiKeyInfo]:
    """List all API keys (without raw keys)."""
    db = await get_db()
    cursor = await db.execute(
        "SELECT id, name, key_prefix, requests_per_minute, requests_per_day, is_active, created_at "
        "FROM api_keys ORDER BY created_at DESC"
    )
    rows = await cursor.fetchall()

    return [
        ApiKeyInfo(
            id=row["id"],
            name=row["name"],
            key_prefix=row["key_prefix"],
            requests_per_minute=row["requests_per_minute"],
            requests_per_day=row["requests_per_day"],
            is_active=bool(row["is_active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )
        for row in rows
    ]


async def delete_api_key(key_id: str) -> bool:
    """Revoke (soft-delete) an API key. Returns True if found."""
    db = await get_db()
    cursor = await db.execute(
        "UPDATE api_keys SET is_active = 0 WHERE id = ? AND is_active = 1",
        (key_id,),
    )
    await db.commit()

    deleted = cursor.rowcount > 0
    if deleted:
        logger.info("Revoked API key %s", key_id)
    return deleted


async def verify_api_key(raw_key: str) -> Optional[ApiKeyInfo]:
    """Verify a raw API key and return its info, or None if invalid."""
    if not raw_key or not raw_key.startswith(_KEY_PREFIX):
        return None

    key_hash = hash_key(raw_key)
    db = await get_db()
    cursor = await db.execute(
        "SELECT id, name, key_prefix, requests_per_minute, requests_per_day, is_active, created_at "
        "FROM api_keys WHERE key_hash = ?",
        (key_hash,),
    )
    row = await cursor.fetchone()

    if row is None or not row["is_active"]:
        return None

    return ApiKeyInfo(
        id=row["id"],
        name=row["name"],
        key_prefix=row["key_prefix"],
        requests_per_minute=row["requests_per_minute"],
        requests_per_day=row["requests_per_day"],
        is_active=bool(row["is_active"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )
