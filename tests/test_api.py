"""Integration tests: full request -> SQLite -> response."""


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_shorten_then_redirect(client):
    r = client.post("/shorten", json={"long_url": "https://www.google.com"})
    assert r.status_code == 201
    code = r.json()["short_code"]
    assert len(code) == 7

    # follow_redirects=False so we can inspect the 307 itself.
    r2 = client.get(f"/{code}", follow_redirects=False)
    assert r2.status_code == 307
    assert r2.headers["location"] == "https://www.google.com/"


def test_reject_non_http_scheme(client):
    r = client.post("/shorten", json={"long_url": "javascript:alert(1)"})
    assert r.status_code == 422   # Pydantic HttpUrl rejects it


def test_reject_private_ip(client):
    r = client.post("/shorten", json={"long_url": "http://169.254.169.254/"})
    assert r.status_code == 400


def test_unknown_code_404(client):
    assert client.get("/doesnotexist", follow_redirects=False).status_code == 404


def test_preview_does_not_redirect(client):
    code = client.post("/shorten", json={"long_url": "https://example.com"}).json()["short_code"]
    r = client.get(f"/{code}+")
    assert r.status_code == 200
    assert r.json()["long_url"] == "https://example.com/"


def test_stats_cache_disabled(client):
    # In tests REDIS_URL is empty, so caching is off but the app still works.
    r = client.get("/stats")
    assert r.status_code == 200
    assert r.json()["cache"] == "disabled"


def test_redirect_works_without_cache(client):
    # Proves graceful degradation: no Redis, redirect still succeeds via DB.
    code = client.post("/shorten", json={"long_url": "https://nocache.example.com"}).json()["short_code"]
    r = client.get(f"/{code}", follow_redirects=False)
    assert r.status_code == 307


def test_link_stats_analytics_disabled(client):
    # No MONGO_URL in tests -> analytics endpoint reports disabled, no crash.
    code = client.post("/shorten", json={"long_url": "https://example.org"}).json()["short_code"]
    r = client.get(f"/stats/{code}")
    assert r.status_code == 200
    assert r.json()["analytics"] == "disabled"


def test_redirect_works_without_queue(client):
    # No Redis in tests -> record_click is a no-op, redirect still returns 307.
    code = client.post("/shorten", json={"long_url": "https://noqueue.example.com"}).json()["short_code"]
    assert client.get(f"/{code}", follow_redirects=False).status_code == 307


def test_metrics_endpoint(client):
    # Prometheus scrape endpoint should expose our counters.
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "tracelink_redirects_total" in r.text


def test_rate_limit_disabled_without_redis(client):
    # No Redis in tests -> limiter fails open -> many requests all succeed.
    for _ in range(40):
        resp = client.post("/shorten", json={"long_url": "https://rl.example.com"})
        assert resp.status_code == 201
