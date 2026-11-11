"""
SECURITY LAB - INTENTIONALLY VULNERABLE CODE.

Mounted only when DEMO_MODE=true (see config.py). Each vulnerable route has a
"-safe" twin showing the fix. Follow guides/phase1/03-web-security/README.md.

NEVER enable DEMO_MODE on a server.
"""
import html

from fastapi import APIRouter, Depends, Form, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from .database import get_db

router = APIRouter(prefix="/demo", tags=["security-lab (vulnerable!)"])


# ---------------------------------------------------------------------------
# A. SQL INJECTION
# ---------------------------------------------------------------------------

@router.get("/sqli")
def sqli_vulnerable(code: str, db: Session = Depends(get_db)):
    # BUG: user input pasted straight into SQL text.
    # Try: /demo/sqli?code=x' OR '1'='1
    query = f"SELECT short_code, long_url FROM links WHERE short_code = '{code}'"
    rows = db.execute(text(query)).fetchall()
    return {"query_executed": query, "rows": [dict(r._mapping) for r in rows]}


@router.get("/sqli-safe")
def sqli_safe(code: str, db: Session = Depends(get_db)):
    # FIX: parameterised query. The DB driver sends the SQL and the value
    # separately; the value can never change the meaning of the SQL.
    query = text("SELECT short_code, long_url FROM links WHERE short_code = :code")
    rows = db.execute(query, {"code": code}).fetchall()
    return {"rows": [dict(r._mapping) for r in rows]}


# ---------------------------------------------------------------------------
# B. REFLECTED XSS
# ---------------------------------------------------------------------------

@router.get("/xss", response_class=HTMLResponse)
def xss_vulnerable(name: str = "friend"):
    # BUG: user input placed into HTML without escaping.
    # Try: /demo/xss?name=<img src=x onerror=alert(document.cookie)>
    return f"<h1>Hello {name}</h1>"


@router.get("/xss-safe", response_class=HTMLResponse)
def xss_safe(name: str = "friend"):
    # FIX: escape before inserting into HTML. < becomes &lt; so the browser shows text, not a tag.
    return f"<h1>Hello {html.escape(name)}</h1>"


@router.get("/xss-csp", response_class=HTMLResponse)
def xss_csp_demo(name: str = "friend"):
    # SAME BUG as /demo/xss, but with a Content-Security-Policy header.
    # The injected <script>/onerror still lands in the HTML... and the browser refuses to run it.
    # Open DevTools console to see the CSP violation message.
    resp = HTMLResponse(f"<h1>Hello {name}</h1>")
    resp.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'"
    return resp


# ---------------------------------------------------------------------------
# C. CSRF  (fake requests riding on a logged-in cookie)
# ---------------------------------------------------------------------------

@router.get("/csrf/login")
def csrf_login(response: Response):
    # Simulated login: sets a session cookie. SameSite=Lax is the browser default today.
    response.set_cookie("demo_session", "user-42", httponly=True, samesite="lax")
    return {"message": "logged in as user-42 (cookie set)"}


@router.get("/csrf/delete-all")
def csrf_vulnerable_get(request: Request):
    # BUG #1: a GET request CHANGES state (deletes data).
    # BUG #2: no CSRF token - the cookie alone is trusted.
    # SameSite=Lax still SENDS cookies on top-level navigation (a link click,
    # window.location, meta refresh) - so attacker.html can trigger this.
    if request.cookies.get("demo_session") != "user-42":
        return JSONResponse({"error": "not logged in"}, status_code=401)
    return {"message": "ALL LINKS OF user-42 DELETED (simulated) - CSRF succeeded"}


@router.post("/csrf/delete-all-safe")
def csrf_safe_post(request: Request, csrf_token: str = Form(...)):
    # FIX #1: state changes only on POST (SameSite=Lax blocks cross-site POST cookies).
    # FIX #2: a CSRF token that the attacker cannot know. Real apps generate it
    # per-session and store it server-side; here it is fixed for the demo.
    if request.cookies.get("demo_session") != "user-42":
        return JSONResponse({"error": "not logged in"}, status_code=401)
    if csrf_token != "demo-token-123":
        return JSONResponse({"error": "invalid CSRF token"}, status_code=403)
    return {"message": "deleted (legit request with valid token)"}


# ---------------------------------------------------------------------------
# D. SECRETS IN RESPONSES / LOGS
# ---------------------------------------------------------------------------

@router.get("/leak")
def leak_vulnerable():
    # BUG: debug endpoint that dumps config. Real apps do this by accident with
    # verbose error pages, /debug routes, or printing settings to logs.
    from .config import settings

    return {"database_url": settings.database_url}  # password is inside this string!
