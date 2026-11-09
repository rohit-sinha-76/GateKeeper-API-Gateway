from fastapi import APIRouter
from services.redis_client import get_redis
from services.circuit_breaker import get_circuit_state
from services.load_balancer import load_balancer
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["Monitor"])


@router.get("/stats")
async def get_stats():
    """Return cluster telemetry including rate limit hits, blocks, circuit breaker state, and load balancer stats."""
    total_hits = 0
    total_blocks = 0
    circuit_status = "CLOSED"

    try:
        redis = await get_redis()
        hits_val = await redis.get("global_hits")
        blocks_val = await redis.get("global_blocks")
        if hits_val:
            total_hits = int(hits_val)
        if blocks_val:
            total_blocks = int(blocks_val)
    except Exception as e:
        logger.warning("Failed to fetch global hits/blocks from Redis", extra={"error": str(e)})

    try:
        circuit_state = await get_circuit_state("upstream")
        circuit_status = circuit_state.value if hasattr(circuit_state, "value") else str(circuit_state)
    except Exception as e:
        logger.warning("Failed to fetch circuit state", extra={"error": str(e)})

    allowed = max(0, total_hits - total_blocks)
    lb_stats = load_balancer.get_stats()

    return {
        "total_hits": total_hits,
        "total_blocks": total_blocks,
        "allowed": allowed,
        "circuit_breaker": circuit_status,
        "load_balancer": lb_stats,
    }
