import time
import uuid
import contextvars
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from utils.logger import get_logger, request_id_ctx_var

logger = get_logger(__name__)


class TracingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        # Set request_id in contextvar for logger integration
        token = request_id_ctx_var.set(request_id)

        response = None
        try:
            response = await call_next(request)
        finally:
            # Ensure contextvar is reset regardless of outcome
            request_id_ctx_var.reset(token)
            
            duration_ms = round((time.time() - start_time) * 1000, 2)
            
            if response:
                response.headers["X-Request-ID"] = request_id
                response.headers["X-Process-Time"] = f"{duration_ms}ms"

            logger.info(
                "HTTP Request Completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code if response else 500,
                    "duration_ms": duration_ms,
                },
            )

        return response
