from app.core.middleware import RequestIDMiddleware
from app.core.protection import BodyLimitMiddleware, RateLimitMiddleware
from app.main import app
from fastapi import FastAPI
from fastapi.testclient import TestClient


def small_app(**limits):
    api = FastAPI()
    api.add_middleware(RateLimitMiddleware, **limits)
    api.add_middleware(RequestIDMiddleware)

    @api.post("/api/v1/analyze/url")
    def analyze():
        return {"ok": True}

    @api.get("/api/v1/health")
    def health():
        return {"status": "ok"}

    return TestClient(api)


def test_rate_limit_blocks_with_retry_after_and_error_format():
    c = small_app(analyze_per_minute=2, other_per_minute=2)
    assert c.post("/api/v1/analyze/url").status_code == 200
    assert c.post("/api/v1/analyze/url").status_code == 200
    r = c.post("/api/v1/analyze/url")
    assert r.status_code == 429
    assert r.headers["retry-after"].isdigit()
    err = r.json()["error"]
    assert err["code"] == "rate_limited" and err["request_id"]


def test_health_is_never_limited():
    c = small_app(analyze_per_minute=1, other_per_minute=1)
    assert all(c.get("/api/v1/health").status_code == 200 for _ in range(5))


def test_zero_disables_the_limit():
    c = small_app(analyze_per_minute=0, other_per_minute=0)
    assert all(c.post("/api/v1/analyze/url").status_code == 200 for _ in range(5))


def test_oversized_body_rejected_early():
    api = FastAPI()
    api.add_middleware(BodyLimitMiddleware, max_bytes=100)

    @api.post("/x")
    def x():
        return {"ok": True}

    c = TestClient(api)
    assert c.post("/x", content=b"a" * 50).status_code == 200
    assert c.post("/x", content=b"a" * 500).status_code == 413


def test_security_headers_present():
    r = TestClient(app).get("/api/v1/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["referrer-policy"] == "no-referrer"