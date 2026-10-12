from fastapi import FastAPI
from utils.logger import get_logger
from middleware.tracing import TracingMiddleware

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
