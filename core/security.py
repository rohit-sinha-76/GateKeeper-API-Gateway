from fastapi import Request

async def extract_api_key(request: Request) -> str | None:
    """
    Extract the 'X-API-Key' from incoming request headers.
    """
    return request.headers.get("X-API-Key")
