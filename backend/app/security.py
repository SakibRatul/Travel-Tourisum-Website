"""Security helpers: rate limiting, request size limit, security headers,
admin authentication and privacy-preserving IP hashing."""
import hashlib
import hmac
import threading
import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import get_settings


def client_ip(request: Request) -> str:
    # Behind a proxy (Render, Railway, nginx…) run uvicorn with
    # --proxy-headers --forwarded-allow-ips="<proxy ip>" so this is the real visitor IP.
    return request.client.host if request.client else "unknown"


def hash_ip(ip: str) -> str:
    """Store a keyed hash, never the raw IP address (privacy / GDPR friendly)."""
    key = get_settings().secret_key.encode()
    return hmac.new(key, ip.encode(), hashlib.sha256).hexdigest()


class RateLimiter:
    """Sliding-window limiter: N requests per minute per IP per endpoint.

    In-memory, so it is per server process. For several servers, put the same
    logic on Redis or use the hosting provider's rate limiting.
    """

    def __init__(self) -> None:
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window: float = 60.0) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            if len(self._hits) > 50_000:  # never let memory grow without bound
                self._hits.clear()
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def rate_limit(request: Request) -> None:
    key = f"{request.url.path}:{client_ip(request)}"
    if not limiter.check(key, get_settings().rate_limit_per_minute):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please wait a minute and try again.")


class BodySizeLimit(BaseHTTPMiddleware):
    """Reject oversized bodies before they are read into memory."""

    async def dispatch(self, request: Request, call_next):
        limit = get_settings().max_body_bytes
        length = request.headers.get("content-length")
        if length is not None:
            try:
                if int(length) > limit:
                    return JSONResponse({"detail": "Request too large."}, status_code=413)
            except ValueError:
                return JSONResponse({"detail": "Bad request."}, status_code=400)
        elif request.method in ("POST", "PUT", "PATCH"):
            body = await request.body()
            if len(body) > limit:
                return JSONResponse({"detail": "Request too large."}, status_code=413)
        return await call_next(request)


class SecurityHeaders(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        h = response.headers
        h["X-Content-Type-Options"] = "nosniff"
        h["X-Frame-Options"] = "DENY"
        h["Referrer-Policy"] = "no-referrer"
        h["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        h["Cache-Control"] = "no-store"
        h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if not request.url.path.startswith(("/docs", "/openapi.json")):
            h["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return response


_bearer = HTTPBearer(auto_error=False)


def require_admin(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> None:
    token = get_settings().admin_token
    if not token:
        # Admin API is switched off unless ADMIN_TOKEN is configured.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    supplied = creds.credentials if creds else ""
    # constant-time comparison: no timing attack on the token
    if not hmac.compare_digest(supplied.encode(), token.encode()):
        time.sleep(0.5)  # slow down guessing
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unauthorized", headers={"WWW-Authenticate": "Bearer"})
