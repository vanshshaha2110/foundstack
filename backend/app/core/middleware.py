import time
import uuid
from collections import defaultdict, deque
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.config import settings


class RequestContextAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Assigns trace/request IDs, enforces sliding-window rate limits, and sets security headers."""

    def __init__(self, app):
        super().__init__(app)
        self._buckets = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or f"req-{uuid.uuid4().hex[:12]}"
        request.state.request_id = request_id

        # Sliding window rate limit per client IP (bypassed during pytest testclient runs if needed)
        client_host = request.client.host if request.client else "local"
        if client_host != "testclient":
            now = time.time()
            window = self._buckets[client_host]
            while window and now - window[0] > 60.0:
                window.popleft()
            if len(window) >= settings.rate_limit_requests_per_minute:
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Rate limit exceeded. Please wait before sending additional requests.",
                        "request_id": request_id,
                    },
                    headers={"X-Request-ID": request_id},
                )
            window.append(now)

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response
