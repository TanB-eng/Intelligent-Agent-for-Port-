import asyncio

import httpx

from app.core.config import Settings
from app.main import create_app


def test_health_smoke() -> None:
    async def request_health() -> httpx.Response:
        transport = httpx.ASGITransport(app=create_app(Settings(_env_file=None)))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/api/v1/health")

    response = asyncio.run(request_health())

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "api_version": "v1",
        "engine_version": None,
    }
