import asyncio

import httpx
from fastapi import FastAPI

from app.core.config import Settings
from app.main import create_app


def build_test_app() -> FastAPI:
    return create_app(Settings(_env_file=None))


def get(app: FastAPI, path: str) -> httpx.Response:
    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(path)

    return asyncio.run(request())


def test_health_matches_the_exact_contract() -> None:
    response = get(build_test_app(), "/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "api_version": "v1",
        "engine_version": None,
    }


def test_unhandled_exception_uses_internal_error_envelope() -> None:
    app = build_test_app()

    @app.get("/_test/boom")
    def boom() -> None:
        raise RuntimeError("sensitive failure detail")

    response = get(app, "/_test/boom")

    assert response.status_code == 500
    payload = response.json()
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert payload["error"]["message"] == "系统内部错误"
    assert payload["error"]["details"] is None
    assert payload["error"]["trace_id"]
    assert "sensitive failure detail" not in response.text
