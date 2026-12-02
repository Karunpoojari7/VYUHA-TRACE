"""In-memory sliding-window rate limiter middleware (per-IP, per-route group)."""

import time
from collections import defaultdict, deque

from fastapi import status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings


def _parse_rate(spec: str) -> tuple[int, int]:
    """Parse '<count>/<unit>' (e.g. '60/minute') into (max_requests, window_seconds)."""
    try:
        count_str, unit = spec.strip().lower().split("/", 1)
        count = int(count_str)
        window = {"second": 1, "minute": 60, "hour": 3600}.get(unit, 60)
        return count, window
    except Exception:
        return 60, 60


class SlidingWindowRateLimiter:
    """Thread-safe-in-event-loop sliding window rate limiter."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        self._buckets.clear()

    def allow(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._buckets[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - bucket[0])))
            return False, retry_after

        bucket.append(now)
        return True, 0


rate_limiter = SlidingWindowRateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply route-group rate limits to API requests."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path
        if path in ("/health", "/docs", "/redoc", "/openapi.json"):
            return await call_next(request)

        settings = get_settings()
        if path.startswith(f"{settings.API_V1_PREFIX}/auth"):
            max_req, window = _parse_rate(settings.RATE_LIMIT_AUTH)
            group = "auth"
        elif path.startswith(f"{settings.API_V1_PREFIX}/osint") or path.startswith(
            f"{settings.API_V1_PREFIX}/investigate"
        ):
            max_req, window = _parse_rate(settings.RATE_LIMIT_OSINT)
            group = "osint"
        else:
            max_req, window = _parse_rate(settings.RATE_LIMIT_DEFAULT)
            group = "default"

        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = rate_limiter.allow(f"{group}:{client_ip}", max_req, window)
        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(retry_after)},
                content={
                    "success": False,
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Rate limit exceeded. Please retry later.",
                        "details": {"retry_after_seconds": retry_after},
                    },
                },
            )

        return await call_next(request)
