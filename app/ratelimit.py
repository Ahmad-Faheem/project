"""
Distributed rate limiter (sliding-window, Redis).

Phase 1 used Nginx limit_req (good, but per-Nginx and coarse). Now that we run
MULTIPLE app instances, we want ONE shared limit across all of them, per client,
with exact counting. Redis is the shared memory where that count lives.

Sliding-window algorithm (per client key):
  - keep a Redis sorted set of request timestamps
  - on each request: drop timestamps older than the window, count what's left
  - if count >= limit -> reject (HTTP 429); else add 'now' and allow
Unlike a fixed window, this has no burst at the boundary between two windows.

Fails OPEN: if Redis is down we allow the request (availability over strictness
for a URL shortener). A stricter app might fail closed.
"""
import time

import redis
from fastapi import HTTPException, Request

from .config import settings

WINDOW_SECONDS = 60
MAX_REQUESTS = 30        # per client per window, on the protected route

_client: redis.Redis | None = None


def _limiter() -> redis.Redis | None:
    global _client
    if not settings.redis_url:
        return None
    if _client is None:
        try:
            _client = redis.Redis.from_url(
                settings.redis_url, decode_responses=True,
                socket_connect_timeout=1, socket_timeout=1,
            )
            _client.ping()
        except redis.RedisError:
            _client = None
    return _client


def _client_id(request: Request) -> str:
    # Real client IP (Nginx passes it via X-Forwarded-For; see Phase 1).
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(request: Request) -> None:
    """FastAPI dependency. Raises 429 if the caller exceeded the limit."""
    client = _limiter()
    if client is None:
        return  # fail open: no Redis, no limit

    key = f"ratelimit:{_client_id(request)}"
    now = time.time()
    window_start = now - WINDOW_SECONDS

    try:
        pipe = client.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)   # drop old timestamps
        pipe.zcard(key)                                # how many remain
        pipe.zadd(key, {str(now): now})                # record this request
        pipe.expire(key, WINDOW_SECONDS)               # auto-clean idle keys
        _, count, _, _ = pipe.execute()
    except redis.RedisError:
        return  # fail open

    if count >= MAX_REQUESTS:
        # import here to avoid a cycle at module load
        from .metrics import RATE_LIMITED
        RATE_LIMITED.inc()
        raise HTTPException(
            status_code=429,
            detail="Too many requests, slow down",
            headers={"Retry-After": str(WINDOW_SECONDS)},
        )
