from fastapi import FastAPI, Depends
from utils.logger import get_logger
from middleware.tracing import TracingMiddleware
from routers.proxy import router as proxy_router
from core.security import verify_api_key, ClientIdentity

logger = get_logger(__name__)

app = FastAPI(
    title="GateKeeper API Gateway",
    version="1.0.0"
)

app.add_middleware(TracingMiddleware)

logger.info("Initializing GateKeeper API Gateway application")

@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "1.0.0"}

app.include_router(proxy_router, dependencies=[Depends(verify_api_key)])
