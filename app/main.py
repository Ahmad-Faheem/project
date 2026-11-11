"""
TraceLink - Phase 1 monolith (security-hardened version).

Routes:
  GET  /                 -> frontend page (app/static/index.html)
  GET  /health           -> uptime check
  POST /shorten          -> store a long URL, return a short code
  GET  /{short_code}+    -> PREVIEW: shows where the link goes WITHOUT redirecting
  GET  /{short_code}     -> redirect to the long URL
  /demo/*                -> intentionally vulnerable lab, only when DEMO_MODE=true
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import make_asgi_app
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, engine, get_db
from .models import Link
from .schemas import LinkPreview, ShortenRequest, ShortenResponse
from .cache import cache_get, cache_set
from .events import record_click
from .metrics import CACHE_HITS, CACHE_MISSES, LINKS_CREATED, REDIRECTS
from .ratelimit import rate_limit
from .security import SecurityHeadersMiddleware, generate_code, validate_target_url

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Phase 1: create tables on startup. Phase 2: Alembic migrations own the
    # schema, so this is turned off (AUTO_CREATE_TABLES=false) in production.
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="TraceLink", version="0.2.0", lifespan=lifespan)

# Every response gets CSP + anti-clickjacking + nosniff headers.
app.add_middleware(SecurityHeadersMiddleware)

# Frontend assets (HTML/CSS/JS). Served from our own origin so CSP 'self' allows them.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Prometheus scrapes this endpoint to collect metrics.
app.mount("/metrics", make_asgi_app())

if settings.demo_mode:
    # Vulnerable routes exist ONLY for learning. See guides/phase1/03-web-security.
    from .demo_security import router as demo_router

    app.include_router(demo_router)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats")
def stats():
    """Cache hit/miss counters from Redis INFO - lets you SEE caching working."""
    from .cache import get_cache

    client = get_cache()
    if client is None:
        return {"cache": "disabled"}
    info = client.info("stats")
    hits = info.get("keyspace_hits", 0)
    misses = info.get("keyspace_misses", 0)
    total = hits + misses
    return {
        "cache": "enabled",
        "hits": hits,
        "misses": misses,
        "hit_ratio": round(hits / total, 3) if total else None,
    }


@app.get("/stats/{short_code}")
def link_stats(short_code: str):
    """Click analytics for one short code, read from MongoDB (not the main DB)."""
    if not settings.mongo_url:
        return {"analytics": "disabled"}
    from pymongo import MongoClient

    clicks = MongoClient(settings.mongo_url)["tracelink"]["clicks"]
    total = clicks.count_documents({"short_code": short_code})
    # top referrers via aggregation pipeline
    top_ref = list(clicks.aggregate([
        {"$match": {"short_code": short_code}},
        {"$group": {"_id": "$referrer", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5},
    ]))
    return {
        "short_code": short_code,
        "total_clicks": total,
        "top_referrers": [{"referrer": r["_id"] or "direct", "count": r["count"]} for r in top_ref],
    }


@app.post("/shorten", response_model=ShortenResponse, status_code=status.HTTP_201_CREATED,
          dependencies=[Depends(rate_limit)])
def shorten(payload: ShortenRequest, db: Session = Depends(get_db)):
    # Layer 1: Pydantic HttpUrl (scheme must be http/https).
    # Layer 2: our own checks (private IPs, blocklist, self-redirect loops).
    long_url = validate_target_url(str(payload.long_url))

    # Random codes can collide (astronomically rare at 62^7). Retry a few times.
    for _ in range(5):
        link = Link(long_url=long_url, short_code=generate_code())
        db.add(link)
        try:
            db.commit()
            break
        except IntegrityError:  # UNIQUE constraint on short_code hit
            db.rollback()
    else:
        raise HTTPException(500, "Could not generate a unique code, please retry")

    db.refresh(link)
    LINKS_CREATED.inc()
    return ShortenResponse(
        short_code=link.short_code,
        short_url=f"{settings.base_url}/{link.short_code}",
        long_url=link.long_url,
    )


def _get_link_or_404(short_code: str, db: Session) -> Link:
    # ORM query = parameterised SQL. The value of short_code is never pasted
    # into the SQL text, so SQL injection is impossible here.
    link = db.query(Link).filter(Link.short_code == short_code).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    return link


# Must be declared BEFORE /{short_code} or FastAPI would match that route first.
@app.get("/{short_code}+", response_model=LinkPreview)
def preview(short_code: str, db: Session = Depends(get_db)):
    """
    Preview a short link without following it (same idea as adding '+' to a bit.ly link).
    Lets a cautious user see the destination before clicking - a defence against
    phishing links hidden behind a shortener.
    """
    link = _get_link_or_404(short_code, db)
    return LinkPreview(short_code=link.short_code, long_url=link.long_url, created_at=link.created_at)


@app.get("/{short_code}")
def redirect(short_code: str, request: Request, db: Session = Depends(get_db)):
    # Cache-aside step 1+2: try Redis first (microsecond read, no DB hit).
    long_url = cache_get(short_code)

    if long_url is None:
        # Cache MISS: fall back to the database...
        CACHE_MISSES.inc()
        link = _get_link_or_404(short_code, db)
        long_url = link.long_url
        # ...then populate the cache so the next click is a HIT.
        cache_set(short_code, long_url)
    else:
        CACHE_HITS.inc()

    REDIRECTS.inc()

    # Fire-and-forget analytics: push a click event to the queue, then redirect.
    # This does NOT touch the main DB and does NOT block the user.
    record_click(
        short_code=short_code,
        ip=request.client.host if request.client else "",
        user_agent=request.headers.get("user-agent", ""),
        referrer=request.headers.get("referer", ""),
    )

    # 307 = temporary redirect. Browsers do NOT cache it, so every click
    # still hits our server (needed for analytics).
    # 301 would be cached by the browser and we'd lose visibility.
    return RedirectResponse(url=long_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
