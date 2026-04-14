"""Monitoring and statistics endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Query

from database import get_db
from models.log_entry import LogListResponse, LogQueryParams
from services.logger import query_logs

router = APIRouter(tags=["stats"])


@router.get("/api/stats")
async def overall_stats(
    period: str = Query(default="24h", regex="^(1h|24h|7d|30d)$"),
):
    """Aggregate stats for the given period."""
    delta_map = {
        "1h": timedelta(hours=1),
        "24h": timedelta(hours=24),
        "7d": timedelta(days=7),
        "30d": timedelta(days=30),
    }
    since = (datetime.utcnow() - delta_map[period]).isoformat()

    db = await get_db()

    # Total calls
    cur = await db.execute(
        "SELECT COUNT(*) FROM call_logs WHERE timestamp >= ?", (since,)
    )
    total = (await cur.fetchone())[0]

    # Success count
    cur = await db.execute(
        "SELECT COUNT(*) FROM call_logs WHERE timestamp >= ? AND status = 'success'",
        (since,),
    )
    success = (await cur.fetchone())[0]

    # Avg latency
    cur = await db.execute(
        "SELECT AVG(response_time_ms) FROM call_logs WHERE timestamp >= ?", (since,)
    )
    avg_latency = (await cur.fetchone())[0] or 0

    # Error count
    errors = total - success

    return {
        "period": period,
        "total_calls": total,
        "success_count": success,
        "error_count": errors,
        "success_rate": round(success / total * 100, 1) if total > 0 else 100.0,
        "avg_latency_ms": round(avg_latency, 2),
    }


@router.get("/api/stats/by-server")
async def stats_by_server(
    period: str = Query(default="24h", regex="^(1h|24h|7d|30d)$"),
):
    """Per-server stats breakdown."""
    delta_map = {
        "1h": timedelta(hours=1),
        "24h": timedelta(hours=24),
        "7d": timedelta(days=7),
        "30d": timedelta(days=30),
    }
    since = (datetime.utcnow() - delta_map[period]).isoformat()

    db = await get_db()
    cursor = await db.execute(
        """
        SELECT server_name,
               COUNT(*) as total,
               SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success,
               AVG(response_time_ms) as avg_latency
        FROM call_logs
        WHERE timestamp >= ?
        GROUP BY server_name
        ORDER BY total DESC
        """,
        (since,),
    )
    rows = await cursor.fetchall()

    return {
        "period": period,
        "servers": [
            {
                "name": row[0],
                "total_calls": row[1],
                "success_count": row[2],
                "avg_latency_ms": round(row[3] or 0, 2),
            }
            for row in rows
        ],
    }


@router.get("/api/stats/by-key")
async def stats_by_key(
    period: str = Query(default="24h", regex="^(1h|24h|7d|30d)$"),
):
    """Per-API-key usage breakdown."""
    delta_map = {
        "1h": timedelta(hours=1),
        "24h": timedelta(hours=24),
        "7d": timedelta(days=7),
        "30d": timedelta(days=30),
    }
    since = (datetime.utcnow() - delta_map[period]).isoformat()

    db = await get_db()
    cursor = await db.execute(
        """
        SELECT api_key_id, api_key_name,
               COUNT(*) as total,
               SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success,
               AVG(response_time_ms) as avg_latency
        FROM call_logs
        WHERE timestamp >= ?
        GROUP BY api_key_id
        ORDER BY total DESC
        """,
        (since,),
    )
    rows = await cursor.fetchall()

    return {
        "period": period,
        "keys": [
            {
                "id": row[0],
                "name": row[1],
                "total_calls": row[2],
                "success_count": row[3],
                "avg_latency_ms": round(row[4] or 0, 2),
            }
            for row in rows
        ],
    }


@router.get("/api/logs", response_model=LogListResponse)
async def get_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    api_key_id: Optional[str] = None,
    server_name: Optional[str] = None,
    method: Optional[str] = None,
    status: Optional[str] = None,
):
    """Query proxied call logs with filtering and pagination."""
    params = LogQueryParams(
        page=page,
        page_size=page_size,
        api_key_id=api_key_id,
        server_name=server_name,
        method=method,
        status=status,
    )
    return await query_logs(params)
