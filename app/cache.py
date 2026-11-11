"""
Redis cache (cache-aside pattern).

Why: a link is written once but read (clicked) millions of times. Hitting
PostgreSQL on every redirect wastes the database. We keep hot short_code ->
long_url mappings in Redis (in-memory, microsecond reads).

Cache-aside flow on redirect:
  1. look in Redis
  2. HIT  -> use it, skip the DB
  3. MISS -> read DB, then store in Redis for next time (with a TTL)

Redis is optional: if REDIS_URL is unset or Redis is down, the app still
works (it just always reads the DB). Cache must never be a single point of failure.
"""
import redis

from .config import settings

# TTL = how long a cached entry lives. Short links rarely change, so a long
# TTL is fine; the TTL mainly bounds memory and staleness.
CACHE_TTL_SECONDS = 24 * 60 * 60  # 1 day

_client: redis.Redis | None = None


def get_cache() -> redis.Redis | None:
    """Return a shared Redis client, or None if caching is disabled/unavailable."""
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


def cache_get(short_code: str) -> str | None:
    client = get_cache()
    if client is None:
        return None
    try:
        return client.get(f"link:{short_code}")
    except redis.RedisError:
        return None  # degrade gracefully: treat as a miss


def cache_set(short_code: str, long_url: str) -> None:
    client = get_cache()
    if client is None:
        return
    try:
        client.setex(f"link:{short_code}", CACHE_TTL_SECONDS, long_url)
    except redis.RedisError:
        pass  # never let a cache failure break a redirect
