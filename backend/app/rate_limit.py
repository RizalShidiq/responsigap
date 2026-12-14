import threading
import time
from collections import deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status

from .config import get_settings


class _InMemoryRateLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = {}

    def check(self, bucket_key: str, limit: int, window_seconds: int) -> int | None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets.setdefault(bucket_key, deque())
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(window_seconds - (now - q[0])) + 1)
                return retry_after
            q.append(now)
        return None

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


_limiter = _InMemoryRateLimiter()


def reset_rate_limits() -> None:
    _limiter.reset()


def rate_limit(key_prefix: str, limit: int, window_seconds: int = 60):
    """FastAPI dependency enforcing a sliding-window per-IP rate limit."""

    def _dependency(request: Request) -> None:
        if not get_settings().rate_limit_enabled:
            return
        forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        client_ip = forwarded or (request.client.host if request.client else "unknown")
        retry_after = _limiter.check(f"{key_prefix}:{client_ip}", limit, window_seconds)
        if retry_after is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Terlalu banyak permintaan. Silakan coba lagi sebentar.",
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency
