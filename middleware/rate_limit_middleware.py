from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from core.config import settings
from services.rate_limiter import check_rate_limit
from utils.logger import get_logger

logger = get_logger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks or monitoring if needed
        if request.url.path in ("/health", "/monitor") or request.url.path.startswith("/api/v1/admin/auth"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "127.0.0.1"
        # Extract API key if available in headers
        header_name = getattr(settings, "API_KEY_HEADER_NAME", "X-API-Key")
        api_key = request.headers.get(header_name, "anonymous")
        
        tier = getattr(settings, "RATE_LIMIT_DEFAULT_TIER", "free")
        identifier = f"{client_ip}:{api_key}"

        allowed, limit, remaining = await check_rate_limit(
            identifier=identifier,
            tier=tier,
            client_ip=client_ip,
        )

        if not allowed:
            logger.warning("Rate limit exceeded", extra={"identifier": identifier, "client_ip": client_ip})
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for tier '{tier}'. Try again later.",
                headers={
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Tier": tier,
                    "Retry-After": str(settings.RATE_LIMIT_WINDOW_SECONDS),
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Tier"] = tier
        return response
