import time
from collections import deque

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


def _error(code: str, message: str, request, status: int, headers: dict | None = None):
    return JSONResponse(
        {"error": {"code": code, "message": message,
                   "request_id": getattr(request.state, "request_id", None), "details": None}},
        status_code=status, headers=headers,
    )


class BodyLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests whose declared size is too large. Chunked bodies are not covered."""

    def __init__(self, app, max_bytes: int = 8 * 1024 * 1024):
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request, call_next):
        declared = request.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > self.max_bytes:
            return _error("payload_too_large", "The request is too large", request, 413)
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory limit per client address. 0 disables a limit. Resets when the server restarts."""

    def __init__(self, app, analyze_per_minute: int = 20, other_per_minute: int = 120,
                 window_seconds: float = 60.0, max_keys: int = 10_000):
        super().__init__(app)
        self.limits = {"analyze": analyze_per_minute, "other": other_per_minute}
        self.window = window_seconds
        self.max_keys = max_keys
        self.hits: dict[tuple[str, str], deque[float]] = {}

    async def dispatch(self, request, call_next):
        path = request.url.path
        if not path.startswith("/api/") or path.endswith("/health"):
            return await call_next(request)
        bucket = "analyze" if request.method == "POST" and "/analyze/" in path else "other"
        limit = self.limits[bucket]
        if limit <= 0:
            return await call_next(request)

        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        recent = self.hits.setdefault((client, bucket), deque())
        while recent and now - recent[0] > self.window:
            recent.popleft()
        if len(recent) >= limit:
            retry = int(self.window - (now - recent[0])) + 1
            return _error("rate_limited", "Too many requests. Please wait and try again.",
                          request, 429, {"Retry-After": str(retry)})
        recent.append(now)
        if len(self.hits) > self.max_keys:  # keep memory bounded
            self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] <= self.window}
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response