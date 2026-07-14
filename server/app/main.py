import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.core.contracts import ApiError, ApiErrorBody, HealthResponse
from app.core.logging import configure_logging
from app.core.router_registry import (
    discover_router_descriptors,
    register_router_descriptors,
)
from app.core.static_hosting import configure_static_hosting


logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or Settings()
    configure_logging(active_settings.log_level)

    application = FastAPI(title="港链灵枢 API")

    @application.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, error: Exception) -> JSONResponse:
        trace_id = uuid4().hex
        logger.exception("unhandled_exception", exc_info=error, extra={"trace_id": trace_id})
        response = ApiError(
            error=ApiErrorBody(
                code="INTERNAL_ERROR",
                message="系统内部错误",
                details=None,
                trace_id=trace_id,
            )
        )
        return JSONResponse(status_code=500, content=response.model_dump())

    @application.get("/api/v1/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        return HealthResponse()

    register_router_descriptors(application, discover_router_descriptors())

    if active_settings.serve_static:
        configure_static_hosting(application, active_settings.web_dist_dir)

    return application


app = create_app()
