"""
Click-event producer.

On every redirect we want to record analytics (which code, when, which IP,
which browser, referrer). Writing that to a database ON the redirect would
slow every click and, at scale, crash the DB.

Instead: redirect immediately, and PUSH a small "click event" into a Redis
list (our queue). A separate worker process pops events in batches and writes
them to the analytics store. This decouples the fast read path from the slow
write path.

Like the cache, this is best-effort: if Redis is down, the redirect still
works - we just lose that one analytics event. A missed stat must never cost
a user their redirect.
"""
import json
from datetime import datetime, timezone

import redis

from .config import settings

QUEUE_KEY = "clicks:queue"

_client: redis.Redis | None = None


def _producer() -> redis.Redis | None:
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


def record_click(short_code: str, ip: str, user_agent: str, referrer: str) -> None:
    """Fire-and-forget: push one click event onto the queue. Never raises."""
    client = _producer()
    if client is None:
        return
    event = {
        "short_code": short_code,
        "ts": datetime.now(timezone.utc).isoformat(),
        "ip": ip,
        "user_agent": user_agent[:300],   # cap size
        "referrer": referrer[:500],
    }
    try:
        # RPUSH appends to the right; the worker pops from the left (FIFO queue).
        client.rpush(QUEUE_KEY, json.dumps(event))
    except redis.RedisError:
        pass  # best-effort: losing one analytics event is acceptable
