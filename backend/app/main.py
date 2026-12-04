import logging
import os
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analyze, history
from app.core.errors import register_error_handlers
from app.core.logging_redaction import RedactingFilter
from app.core.middleware import RequestIDMiddleware
from app.core.config import check_env, get_cors_origins, get_rate_limits, get_model_dirs
from app.core.protection import (
    BodyLimitMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)

# Log redaction: remove emails, URLs with query strings, potential secrets from log output
logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s %(message)s")
logging.getLogger().handlers[0].addFilter(RedactingFilter())

# Validate environment before starting
check_env()

app = FastAPI(title="PhishGuard Fusion AI")

# CORS: restrict to configured origins (comma-separated) or allow none in production
cors_origins = get_cors_origins()
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-API-Key", "X-Request-ID"],
    )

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
register_error_handlers(app)


@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "version": "0.1.0",
        "time": datetime.now(UTC).isoformat(),
    }   