"""Database setup and initialization for MCP Gateway."""

from __future__ import annotations

import logging
from typing import Optional

import aiosqlite

logger = logging.getLogger("mcp_gateway.database")

_db: Optional[aiosqlite.Connection] = None


async def get_db() -> aiosqlite.Connection:
    """Get the shared database connection."""
    if _db is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return _db


async def init_db(db_path: str) -> aiosqlite.Connection:
    """Initialize SQLite database and run schema migrations."""
    global _db

    _db = await aiosqlite.connect(db_path)
    _db.row_factory = aiosqlite.Row

    await _db.execute("PRAGMA journal_mode=WAL")
    await _db.execute("PRAGMA foreign_keys=ON")

    await _create_tables(_db)
    await _db.commit()

    logger.info("Database initialized at %s", db_path)
    return _db


async def close_db() -> None:
    """Close the database connection."""
    global _db
    if _db is not None:
        await _db.close()
        _db = None
        logger.info("Database connection closed")


async def _create_tables(db: aiosqlite.Connection) -> None:
    """Create or migrate database tables."""

    await db.execute("""
        CREATE TABLE IF NOT EXISTS api_keys (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            key_hash TEXT NOT NULL UNIQUE,
            key_prefix TEXT NOT NULL,
            requests_per_minute INTEGER NOT NULL DEFAULT 60,
            requests_per_day INTEGER NOT NULL DEFAULT 10000,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    await db.execute("""
        CREATE TABLE IF NOT EXISTS call_logs (
            id TEXT PRIMARY KEY,
            timestamp TEXT NOT NULL DEFAULT (datetime('now')),
            api_key_id TEXT NOT NULL,
            api_key_name TEXT NOT NULL DEFAULT '',
            server_name TEXT NOT NULL,
            method TEXT NOT NULL,
            params_hash TEXT NOT NULL DEFAULT '',
            response_time_ms REAL NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT,
            FOREIGN KEY (api_key_id) REFERENCES api_keys(id)
        )
    """)

    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON call_logs(timestamp)
    """)
    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_logs_api_key_id ON call_logs(api_key_id)
    """)
    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_logs_server_name ON call_logs(server_name)
    """)
    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_logs_status ON call_logs(status)
    """)
