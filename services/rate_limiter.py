"""Rate limiting service — per-key sliding window counters."""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

from models.api_key import ApiKeyInfo

logger = logging.getLogger("mcp_gateway.services.rate_limiter")


@dataclass
class RateLimitState:
    """Tracks rate limit counters for a single API key."""

    minute_requests: list[float] = field(default_factory=list)
    day_requests: list[float] = field(default_factory=list)


class RateLimiter:
    """In-memory sliding window rate limiter."""

    def __init__(self) -> None:
        self._states: dict[str, RateLimitState] = defaultdict(RateLimitState)

    def _cleanup(self, timestamps: list[float], window: float) -> list[float]:
        """Remove timestamps older than the window."""
        cutoff = time.time() - window
        return [t for t in timestamps if t > cutoff]

    def check_and_record(self, key_info: ApiKeyInfo) -> Optional[dict]:
        """Check rate limits and record this request.

        Returns None if allowed, or a dict with limit info if rejected.
        """
        now = time.time()
        state = self._states[key_info.id]

        # Clean up and check minute window
        state.minute_requests = self._cleanup(state.minute_requests, 60.0)
        if len(state.minute_requests) >= key_info.requests_per_minute:
            return {
                "limit": "requests_per_minute",
                "current": len(state.minute_requests),
                "max": key_info.requests_per_minute,
                "retry_after": max(0.0, 60.0 - (now - state.minute_requests[0])),
            }

        # Clean up and check day window
        state.day_requests = self._cleanup(state.day_requests, 86400.0)
        if len(state.day_requests) >= key_info.requests_per_day:
            return {
                "limit": "requests_per_day",
                "current": len(state.day_requests),
                "max": key_info.requests_per_day,
                "retry_after": max(0.0, 86400.0 - (now - state.day_requests[0])),
            }

        # Record the request
        state.minute_requests.append(now)
        state.day_requests.append(now)
        return None
