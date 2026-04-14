"""Log entry Pydantic models."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    """A single proxied request log entry."""

    id: str
    timestamp: datetime
    api_key_id: str
    api_key_name: str
    server_name: str
    method: str
    params_hash: str
    response_time_ms: float
    status: str  # "success" or "error"
    error_message: Optional[str] = None


class LogListResponse(BaseModel):
    """Paginated log list response."""

    total: int
    page: int
    page_size: int
    logs: list[LogEntry]


class LogQueryParams(BaseModel):
    """Query parameters for filtering logs."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)
    api_key_id: Optional[str] = None
    server_name: Optional[str] = None
    method: Optional[str] = None
    status: Optional[str] = None
    since: Optional[datetime] = None
    until: Optional[datetime] = None
