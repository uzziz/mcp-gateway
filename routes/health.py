"""Health check endpoint."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter

router = APIRouter(tags=["health"])

_start_time = datetime.utcnow()


@router.get("/api/health")
async def health_check():
    """Gateway health check."""
    uptime = (datetime.utcnow() - _start_time).total_seconds()
    return {
        "status": "healthy",
        "version": "0.1.0",
        "uptime_seconds": round(uptime, 1),
    }
