"""API key management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from config import load_config
from models.api_key import (
    ApiKeyCreateRequest,
    ApiKeyCreateResponse,
    ApiKeyDeleteResponse,
    ApiKeyListResponse,
)
from services.auth import create_api_key, delete_api_key, list_api_keys

router = APIRouter(prefix="/api/keys", tags=["api-keys"])


@router.post("", response_model=ApiKeyCreateResponse)
async def create_key(request: ApiKeyCreateRequest):
    """Create a new API key. Returns the raw key once — store it securely."""
    cfg = load_config()
    return await create_api_key(
        request,
        default_rpm=cfg.rate_limits.requests_per_minute,
        default_rpd=cfg.rate_limits.requests_per_day,
    )


@router.get("", response_model=ApiKeyListResponse)
async def list_keys():
    """List all API keys (without raw key values)."""
    keys = await list_api_keys()
    return ApiKeyListResponse(keys=keys)


@router.delete("/{key_id}", response_model=ApiKeyDeleteResponse)
async def revoke_key(key_id: str):
    """Revoke an API key."""
    deleted = await delete_api_key(key_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Key not found or already revoked")
    return ApiKeyDeleteResponse(id=key_id, deleted=True)
