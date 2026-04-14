"""Logging service — persists proxied call logs to SQLite."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime
from typing import Any, Optional

from ulid import ULID

from database import get_db
from models.log_entry import LogEntry, LogListResponse, LogQueryParams

logger = logging.getLogger("mcp_gateway.services.logger")


def hash_params(params: Any) -> str:
    """Create a stable hash of request params for dedup/logging."""
    try:
        serialized = json.dumps(params, sort_keys=True, default=str)
    except (TypeError, ValueError):
        serialized = str(params)
    return hashlib.sha256(serialized.encode()).hexdigest()[:16]


async def log_request(
    api_key_id: str,
    api_key_name: str,
    server_name: str,
    method: str,
    params: Any,
    response_time_ms: float,
    status: str,
    error_message: Optional[str] = None,
) -> str:
    """Log a single proxied request. Returns the log entry ID."""
    entry_id = str(ULID())
    params_h = hash_params(params)
    now = datetime.utcnow().isoformat()

    db = await get_db()
    await db.execute(
        """
        INSERT INTO call_logs (id, timestamp, api_key_id, api_key_name, server_name,
                               method, params_hash, response_time_ms, status, error_message)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (entry_id, now, api_key_id, api_key_name, server_name, method, params_h,
         response_time_ms, status, error_message),
    )
    await db.commit()

    logger.debug(
        "Logged request %s: %s -> %s (%.1fms, %s)",
        entry_id, method, server_name, response_time_ms, status,
    )
    return entry_id


async def query_logs(params: LogQueryParams) -> LogListResponse:
    """Query logs with filtering and pagination."""
    db = await get_db()

    where_clauses: list[str] = []
    query_params: list[Any] = []

    if params.api_key_id:
        where_clauses.append("api_key_id = ?")
        query_params.append(params.api_key_id)
    if params.server_name:
        where_clauses.append("server_name = ?")
        query_params.append(params.server_name)
    if params.method:
        where_clauses.append("method LIKE ?")
        query_params.append(f"%{params.method}%")
    if params.status:
        where_clauses.append("status = ?")
        query_params.append(params.status)
    if params.since:
        where_clauses.append("timestamp >= ?")
        query_params.append(params.since.isoformat())
    if params.until:
        where_clauses.append("timestamp <= ?")
        query_params.append(params.until.isoformat())

    where = ""
    if where_clauses:
        where = "WHERE " + " AND ".join(where_clauses)

    # Count total
    count_cursor = await db.execute(f"SELECT COUNT(*) FROM call_logs {where}", query_params)
    total = (await count_cursor.fetchone())[0]

    # Fetch page
    offset = (params.page - 1) * params.page_size
    cursor = await db.execute(
        f"SELECT * FROM call_logs {where} ORDER BY timestamp DESC LIMIT ? OFFSET ?",
        query_params + [params.page_size, offset],
    )
    rows = await cursor.fetchall()

    logs = [
        LogEntry(
            id=row["id"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            api_key_id=row["api_key_id"],
            api_key_name=row["api_key_name"],
            server_name=row["server_name"],
            method=row["method"],
            params_hash=row["params_hash"],
            response_time_ms=row["response_time_ms"],
            status=row["status"],
            error_message=row["error_message"],
        )
        for row in rows
    ]

    return LogListResponse(
        total=total,
        page=params.page,
        page_size=params.page_size,
        logs=logs,
    )
