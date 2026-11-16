import pytest
import pytest_asyncio
import httpx
from main import app


@pytest_asyncio.fixture
async def client():
    """ASGI TestClient connected to the FastAPI gateway application."""
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
