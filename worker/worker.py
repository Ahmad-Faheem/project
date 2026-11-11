"""
Click-event worker (consumer).

Runs as its OWN process/container, separate from the web app. It:
  1. blocks waiting for click events on the Redis queue
  2. collects them into a batch
  3. writes the whole batch to MongoDB in ONE call (batch write = far cheaper
     than one insert per click)

Why MongoDB for analytics (not Postgres)?
  - clicks are append-only, schema-light, and huge in volume
  - we rarely need transactions/joins here, we need fast bulk writes
  - "right database for the right job": Postgres owns the links (source of
    truth), MongoDB owns the firehose of click events.

Run:  python -m worker.worker   (or its own container - see docker-compose)
"""
import json
import os
import signal
import sys
import time

import redis
from pymongo import MongoClient

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
QUEUE_KEY = "clicks:queue"
BATCH_SIZE = 100          # flush when we have this many...
BATCH_TIMEOUT = 2.0       # ...or after this many seconds, whichever first

_running = True


def _stop(signum, frame):
    # Graceful shutdown: finish the current batch, then exit.
    global _running
    _running = False


signal.signal(signal.SIGINT, _stop)
signal.signal(signal.SIGTERM, _stop)


def main() -> None:
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    mongo = MongoClient(MONGO_URL)
    clicks = mongo["tracelink"]["clicks"]

    print(f"[worker] up. queue={QUEUE_KEY} batch={BATCH_SIZE} timeout={BATCH_TIMEOUT}s", flush=True)

    batch = []
    last_flush = time.monotonic()

    while _running:
        # BLPOP blocks up to 'timeout' sec waiting for one item (no busy-looping).
        item = r.blpop(QUEUE_KEY, timeout=1)
        if item is not None:
            _, raw = item
            try:
                batch.append(json.loads(raw))
            except json.JSONDecodeError:
                pass  # skip a malformed event, keep going

        # Flush when batch is full OR the timeout elapsed and we have something.
        full = len(batch) >= BATCH_SIZE
        timed_out = (time.monotonic() - last_flush) >= BATCH_TIMEOUT and batch
        if full or timed_out:
            clicks.insert_many(batch)          # ONE bulk write for the whole batch
            print(f"[worker] wrote {len(batch)} clicks", flush=True)
            batch.clear()
            last_flush = time.monotonic()

    # Drain whatever is left on shutdown.
    if batch:
        clicks.insert_many(batch)
        print(f"[worker] final flush {len(batch)} clicks", flush=True)
    print("[worker] stopped", flush=True)


if __name__ == "__main__":
    sys.exit(main())
