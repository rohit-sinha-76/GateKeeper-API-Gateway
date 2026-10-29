import secrets
from fastapi import Request, HTTPException, status
from pydantic import BaseModel
from core.config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

# Dummy dictionary storing valid API keys and their assigned tiers
VALID_API_KEYS: dict[str, str] = {
    "free-key-abc123": "free",
    "premium-key-xyz789": "premium",
    "internal-key-ops001": "internal",
}


class ClientIdentity(BaseModel):
    api_key: str
    tier: str


async def extract_api_key(request: Request) -> str | None:
    """
    Extract the 'X-API-Key' from incoming request headers.
    """
    header_name = getattr(settings, "API_KEY_HEADER_NAME", "X-API-Key")
    return request.headers.get(header_name)


async def verify_api_key(request: Request) -> ClientIdentity:
    """
    Dependency to verify incoming request API key against VALID_API_KEYS
    using constant-time comparison. Returns strict 401 Unauthorized if missing or invalid.
    """
    api_key = await extract_api_key(request)
    if not api_key:
        logger.warning("Missing API key header in request")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing required API key header.",
            headers={"WWW-Authenticate": getattr(settings, "API_KEY_HEADER_NAME", "X-API-Key")},
        )

    # Constant-time lookup against valid keys
    matched_tier = None
    for valid_key, tier in VALID_API_KEYS.items():
        if secrets.compare_digest(api_key, valid_key):
            matched_tier = tier
            break

    if not matched_tier:
        logger.warning("Invalid API key provided", extra={"api_key_prefix": api_key[:4] + "..." if len(api_key) > 4 else "***"})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key provided.",
            headers={"WWW-Authenticate": getattr(settings, "API_KEY_HEADER_NAME", "X-API-Key")},
        )

    return ClientIdentity(api_key=api_key, tier=matched_tier)


async def verify_admin_key(request: Request) -> ClientIdentity:
    """
    Dependency to verify administrative API key from header or session cookie.
    """
    # 1. Check header
    admin_header_name = getattr(settings, "ADMIN_API_KEY_HEADER_NAME", "X-Admin-Key")
    header_key = request.headers.get(admin_header_name)
    if header_key and secrets.compare_digest(header_key, settings.ADMIN_API_KEY):
        return ClientIdentity(api_key=header_key, tier="internal")

    # 2. Check session cookie
    session_cookie = request.cookies.get("admin_session")
    if session_cookie and verify_admin_session_token(session_cookie):
        return ClientIdentity(api_key="session-cookie-admin", tier="internal")

    logger.warning("Unauthorized access attempt to admin endpoint")
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Administrator authorization required.",
    )


def create_admin_session_token() -> str:
    """Generate a simple HMAC or timestamp admin session token."""
    import time
    timestamp = str(int(time.time()))
    signature = secrets.token_hex(16)
    return f"{timestamp}.{signature}"


def verify_admin_session_token(token: str) -> bool:
    """Verify admin session token format and validity."""
    if not token or "." not in token:
        return False
    parts = token.split(".")
    if len(parts) != 2:
        return False
    try:
        timestamp = int(parts[0])
        # 24 hour expiry
        import time
        if time.time() - timestamp > 86400:
            return False
        return True
    except ValueError:
        return False
