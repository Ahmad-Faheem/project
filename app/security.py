"""
Security helpers for TraceLink.

1. validate_target_url()      -> defends against Unvalidated / Open Redirects and internal-network targets
2. generate_code()            -> random short codes (fixes predictable id->base62 enumeration)
3. SecurityHeadersMiddleware  -> CSP, clickjacking, MIME-sniffing, referrer and permissions headers

See guides/phase1/03-web-security/README.md for the explanation of every line.
"""
import ipaddress
import secrets
from urllib.parse import urlparse

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings
from .shortener import ALPHABET

# ---------------------------------------------------------------------------
# 1. Target URL validation (Open Redirect / SSRF-style targets)
# ---------------------------------------------------------------------------

ALLOWED_SCHEMES = {"http", "https"}

# Hostnames that must never be a redirect target.
BLOCKED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "169.254.169.254",  # cloud metadata endpoint (AWS/GCP/Azure) - classic SSRF target
    "metadata.google.internal",
}


def validate_target_url(url: str) -> str:
    """
    Return the URL if it is safe to redirect to, else raise HTTP 400.

    Pydantic's HttpUrl already rejects non-http(s) schemes such as javascript:
    and data:. This function adds the checks Pydantic does not do.
    """
    parsed = urlparse(url)

    if parsed.scheme not in ALLOWED_SCHEMES:
        raise HTTPException(400, "Only http and https URLs can be shortened")

    host = (parsed.hostname or "").lower()
    if not host:
        raise HTTPException(400, "URL must contain a hostname")

    # a) explicit blocklist
    if host in BLOCKED_HOSTS or host.endswith((".local", ".internal", ".localhost")):
        raise HTTPException(400, "This host cannot be shortened")

    # b) raw IP addresses pointing inside private / reserved ranges
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None  # it's a hostname, not an IP
    if ip is not None and (
        ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast
    ):
        raise HTTPException(400, "Private or reserved IP addresses cannot be shortened")

    # c) redirect loops: a TraceLink short URL pointing at TraceLink itself
    own_host = (urlparse(settings.base_url).hostname or "").lower()
    if own_host and host == own_host:
        raise HTTPException(400, "Cannot shorten a TraceLink URL")

    return url


# ---------------------------------------------------------------------------
# 2. Random short codes
# ---------------------------------------------------------------------------

CODE_LENGTH = 7  # 62^7 = 3.5 trillion combinations


def generate_code(length: int = CODE_LENGTH) -> str:
    """
    Cryptographically random base-62 code.

    `secrets` (not `random`) is used because `random` is predictable if an
    attacker can observe a few outputs. With random codes nobody can walk
    through /1, /2, /3 ... and harvest every link in the database.
    """
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


# ---------------------------------------------------------------------------
# 3. Security headers
# ---------------------------------------------------------------------------

# Paths that load third-party assets (Swagger UI from a CDN) or are the
# deliberately vulnerable demo lab. CSP is NOT applied to these.
CSP_EXEMPT_PREFIXES = ("/docs", "/redoc", "/openapi.json", "/demo")

CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",          # fallback: only load things from our own origin
        "script-src 'self'",           # NO inline scripts, NO external scripts -> XSS payloads can't run
        "style-src 'self'",            # NO inline styles
        "img-src 'self' data:",
        "connect-src 'self'",          # fetch()/XHR only to our own API
        "frame-ancestors 'none'",      # nobody may put us in an <iframe> (clickjacking)
        "form-action 'self'",          # forms may only submit to us
        "base-uri 'self'",             # blocks <base href> hijacking of relative URLs
        "object-src 'none'",           # no Flash/plugins
    ]
)

SECURITY_HEADERS = {
    "X-Frame-Options": "DENY",                     # older-browser version of frame-ancestors
    "X-Content-Type-Options": "nosniff",           # don't let the browser guess MIME types
    "Referrer-Policy": "strict-origin-when-cross-origin",  # don't leak full URLs to other sites
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    # HSTS is set by Nginx only on HTTPS (see deploy/nginx/tracelink.conf)
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if not request.url.path.startswith(CSP_EXEMPT_PREFIXES):
            response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        return response
