"""API Key Pydantic models."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ApiKeyCreateRequest(BaseModel):
    """Request body for creating an API key."""

    name: str = Field(..., min_length=1, max_length=128, description="Human-readable key name")
    requests_per_minute: Optional[int] = Field(
        default=None, ge=1, le=10000, description="Per-minute rate limit (uses default if not set)"
    )
    requests_per_day: Optional[int] = Field(
        default=None, ge=1, le=1_000_000, description="Per-day rate limit (uses default if not set)"
    )


class ApiKeyCreateResponse(BaseModel):
    """Response after creating an API key — includes the raw key (only shown once)."""

    id: str
    name: str
    key: str  # The raw key — shown only at creation time
    requests_per_minute: int
    requests_per_day: int
    created_at: datetime


class ApiKeyInfo(BaseModel):
    """Public API key info (no raw key)."""

    id: str
    name: str
    key_prefix: str  # First 8 chars for identification
    requests_per_minute: int
    requests_per_day: int
    is_active: bool
    created_at: datetime


class ApiKeyListResponse(BaseModel):
    keys: list[ApiKeyInfo]


class ApiKeyDeleteResponse(BaseModel):
    id: str
    deleted: bool
