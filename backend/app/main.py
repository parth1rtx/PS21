import logging
import os
from datetime import UTC, datetime

from fastapi import FastAPI

from app.api import analyze, history
from app.core.errors import register_error_handlers
from app.core.middleware import RequestIDMiddleware
from app.core.protection import (
    BodyLimitMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)

logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="PhishGuard Fusion AI")
app.include_router(analyze.router, prefix="/api/v1")
app.include_router(history.router, prefix="/api/v1")
app.add_middleware(BodyLimitMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    analyze_per_minute=int(os.environ.get("PHISHGUARD_RATE_LIMIT_ANALYZE", "20")),
    other_per_minute=int(os.environ.get("PHISHGUARD_RATE_LIMIT_OTHER", "120")),
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestIDMiddleware)  # keep LAST
app.add_middleware(RequestIDMiddleware)
register_error_handlers(app)


@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "version": "0.1.0",
        "time": datetime.now(UTC).isoformat(),
    }   