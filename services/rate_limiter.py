from core.config import settings
from services.redis_client import get_redis
from utils.logger import get_logger
from redis.exceptions import RedisError

logger = get_logger(__name__)


async def check_rate_limit(identifier: str, tier: str = "free", client_ip: str = "127.0.0.1") -> tuple[bool, int, int]:
    """
    Check tiered rate limit using atomic Redis pipeline operations (INCR + EXPIRE).
    Increments global_hits and global_blocks in Redis for dashboard metrics.
    Returns tuple of (allowed: bool, limit: int, remaining: int).
    Fails open on Redis outages.
    """
    # 1. Check IP Whitelist bypass
    if client_ip in getattr(settings, "RATE_LIMIT_WHITELIST_IPS", []):
        limit = settings.RATE_LIMIT_TIERS.get(tier, settings.RATE_LIMIT_TIERS.get(settings.RATE_LIMIT_DEFAULT_TIER, 60))
        return True, limit, limit

    limit = settings.RATE_LIMIT_TIERS.get(tier, settings.RATE_LIMIT_TIERS.get(settings.RATE_LIMIT_DEFAULT_TIER, 60))
    window = settings.RATE_LIMIT_WINDOW_SECONDS
    redis_key = f"rate_limit:{tier}:{identifier}"

    try:
        redis = await get_redis()
        
        # Atomic Pipeline: INCR + EXPIRE to prevent race conditions and memory leaks
        async with redis.pipeline(transaction=True) as pipe:
            pipe.incr(redis_key)
            pipe.ttl(redis_key)
            results = await pipe.execute()

        current = results[0]
        ttl = results[1]

        # If key was just created or lacks expiration, set expire atomically/immediately
        if current == 1 or ttl < 0:
            await redis.expire(redis_key, window)

        # Track global hits and blocks for monitoring dashboard
        await redis.incr("global_hits")

        if current > limit:
            await redis.incr("global_blocks")
            remaining = 0
            return False, limit, remaining

        remaining = max(0, limit - current)
        return True, limit, remaining

    except (RedisError, ConnectionError, TimeoutError, OSError) as e:
        logger.warning("Redis error during rate limiting; failing open", extra={"error": str(e)})
        # Fail-open resilience
        return True, limit, limit
