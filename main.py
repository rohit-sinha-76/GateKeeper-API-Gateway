from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from utils.logger import get_logger
from middleware.tracing import TracingMiddleware
from routers.proxy import router as proxy_router
from routers.monitor import router as monitor_router
from routers.admin import router as router_admin, auth_router as admin_auth_router
from core.security import verify_api_key, ClientIdentity

logger = get_logger(__name__)

app = FastAPI(
    title="GateKeeper API Gateway",
    version="1.0.0"
)

app.add_middleware(TracingMiddleware)

logger.info("Initializing GateKeeper API Gateway application")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/monitor")
async def monitor_dashboard():
    return FileResponse("static/index.html")

@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "1.0.0"}

# Register monitor and admin routers before the catch-all proxy router
app.include_router(monitor_router)
app.include_router(admin_auth_router)
app.include_router(router_admin)
app.include_router(proxy_router, dependencies=[Depends(verify_api_key)])
