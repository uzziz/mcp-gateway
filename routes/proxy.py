"""MCP proxy endpoint — the core gateway functionality."""

from __future__ import annotations

import time
from typing import Any

import httpx
from fastapi import APIRouter, Header, HTTPException, Request

from config import load_config
from services.auth import verify_api_key
from services.logger import log_request
from services.rate_limiter import RateLimiter

router = APIRouter(tags=["proxy"])

_rate_limiter = RateLimiter()


@router.post("/mcp/{server_name}")
async def proxy_mcp_request(
    server_name: str,
    request: Request,
    authorization: str = Header(..., description="Bearer <api_key>"),
):
    """Proxy a JSON-RPC request to the named upstream MCP server.

    The request body is forwarded as-is. Every call is authenticated,
    rate-limited, and logged.
    """
    # --- Auth ---
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    raw_key = authorization[7:]
    key_info = await verify_api_key(raw_key)
    if key_info is None:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key")

    # --- Rate limit ---
    limit_hit = _rate_limiter.check_and_record(key_info)
    if limit_hit is not None:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: {limit_hit['limit']} ({limit_hit['current']}/{limit_hit['max']})",
            headers={"Retry-After": str(int(limit_hit['retry_after']) + 1)},
        )

    # --- Resolve upstream ---
    cfg = load_config()
    upstream = next((s for s in cfg.servers if s.name == server_name), None)
    if upstream is None:
        raise HTTPException(status_code=404, detail=f"Unknown MCP server: {server_name}")

    # --- Parse request body ---
    body = await request.json()
    method = body.get("method", "unknown")
    params = body.get("params", {})

    # --- Proxy ---
    start = time.time()
    status = "success"
    error_message = None

    try:
        if upstream.transport == "sse":
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    upstream.url,
                    json=body,
                    headers={"Content-Type": "application/json"},
                )
                resp.raise_for_status()
                result = resp.json()
        else:
            # stdio transport — shell out to the command
            raise HTTPException(
                status_code=501,
                detail="Stdio transport not yet supported in this build",
            )
    except httpx.HTTPStatusError as exc:
        status = "error"
        error_message = f"Upstream returned {exc.response.status_code}"
        result = {"error": error_message}
    except httpx.RequestError as exc:
        status = "error"
        error_message = f"Upstream unreachable: {exc}"
        result = {"error": error_message}
    except Exception as exc:
        status = "error"
        error_message = str(exc)
        result = {"error": error_message}

    elapsed_ms = (time.time() - start) * 1000

    # --- Log ---
    await log_request(
        api_key_id=key_info.id,
        api_key_name=key_info.name,
        server_name=server_name,
        method=method,
        params=params,
        response_time_ms=elapsed_ms,
        status=status,
        error_message=error_message,
    )

    if status == "error":
        return {"jsonrpc": "2.0", "error": {"message": error_message}, "id": body.get("id")}

    return result
