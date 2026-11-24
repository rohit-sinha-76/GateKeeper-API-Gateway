from core.config import settings
from services.redis_client import get_redis
from utils.logger import get_logger
from redis.exceptions import RedisError

logger = get_logger(__name__)


async def check_rate_limit(identifier: str, tier: str = "free", client_ip: str = "127.0.0.1") -> tuple[bool, int, int]:
    """
    Check tiered rate limit using atomic Redis pipeline operations (INCR + EXPIRE).
    Increments global_hits and global_blocks in Redis for dashboard metrics.
    
    Args:
        identifier (str): Unique client or API key identifier.
        tier (str): Rate limiting tier (e.g., 'free', 'premium', 'internal').
        client_ip (str): Origin client IP address for whitelist evaluation.
        
    Returns:
        tuple[bool, int, int]: (allowed, limit, remaining)
        
    Fails open gracefully on Redis outages or exceptions.
    """
    # 1. Check IP Whitelist bypass edge case
    whitelist_ips = getattr(settings, "RATE_LIMIT_WHITELIST_IPS", [])
    if client_ip in whitelist_ips:
        configured_tiers = getattr(settings, "RATE_LIMIT_TIERS", {}) 
        default_tier = getattr(settings, "RATE_LIMIT_DEFAULT_TIER", "free")
        limit = configured_tiers.get(tier, configured_tiers.get(default_tier, 60))
        return True, limit, limit

    configured_tiers = getattr(settings, "RATE_LIMIT_TIERS", {}) 
    default_tier = getattr(settings, "RATE_LIMIT_DEFAULT_TIER", "free")
    limit = configured_tiers.get(tier, configured_tiers.get(default_tier, 60))
    window_seconds = getattr(settings, "RATE_LIMIT_WINDOW_SECONDS", 60)
    redis_key = f"rate_limit:{tier}:{identifier}"

    try:
        redis_client = await get_redis()
        if not redis_client:
            logger.warning("Redis client unavailable during rate limit check; failing open")
            return True, limit, limit
        
        # Atomic Pipeline: INCR + TTL to prevent race conditions and memory leaks
        async with redis_client.pipeline(transaction=True) as pipe:
            pipe.incr(redis_key)
            pipe.ttl(redis_key)
            execution_results = await pipe.execute()

        if not execution_results or len(execution_results) < 2:
            return True, limit, limit

        current_count = execution_results[0]
        key_ttl = execution_results[1]

        # If key was just created or lacks expiration, set expire atomically/immediately
        if current_count == 1 or key_ttl < 0:
            await redis_client.expire(redis_key, window_seconds)

        # Track global hits for monitoring dashboard telemetry
        await redis_client.incr("global_hits")

        if current_count > limit:
            await redis_client.incr("global_blocks")
            remaining_quota = 0
            return False, limit, remaining_quota

        remaining_quota = max(0, limit - current_count)
        return True, limit, remaining_quota

    except (RedisError, ConnectionError, TimeoutError, OSError) as redis_exc:
        logger.warning("Redis error during rate limiting; failing open", extra={"error": str(redis_exc)})
        # Fail-open resilience strategy
        return True, limit, limit
