from fastapi import Request
from fastapi.responses import JSONResponse


class GatewayException(Exception):
    """
    Base exception class for all custom errors raised by the GateKeeper API Gateway.
    """
    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


async def gateway_exception_handler(request: Request, exc: GatewayException) -> JSONResponse:
    """
    Global exception handler for GatewayException, serializing the error into a 
    structured JSON payload with the associated request correlation ID.
    """
    request_id = getattr(request.state, "request_id", "unknown") if hasattr(request, "state") else "unknown"
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
            "request_id": request_id,
        },
    )
