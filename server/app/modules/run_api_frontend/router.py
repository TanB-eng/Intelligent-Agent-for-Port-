import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.core.contracts import ApiError, ApiErrorBody
from app.core.router_registry import RouterDescriptor
from app.modules.scenario_data import ScenarioDataError, ScenarioService

from .errors import RunApiError, RunValidationError
from .models import CreateRunRequest
from .persistence import Database
from .service import RunService
from .writer import DatabaseWriter


def create_router(service: RunService) -> APIRouter:
    @asynccontextmanager
    async def lifespan(_application):
        await service.start()
        try:
            yield
        finally:
            await service.stop()
            await service.database.dispose()

    router = APIRouter(lifespan=lifespan)

    @router.get("/scenarios")
    async def list_scenarios():
        return service.list_scenarios()

    @router.get("/scenarios/{scenario_id}")
    async def get_scenario(scenario_id: str):
        try:
            return service.get_scenario_template(scenario_id)
        except (ScenarioDataError, RunApiError) as error:
            return _error_response(error)

    @router.post("/runs", status_code=202)
    async def create_run(payload: dict):
        try:
            request = CreateRunRequest.model_validate(payload)
            return await service.create_run(request)
        except ValidationError as error:
            return _error_response(
                RunValidationError(
                    "请求参数不合法",
                    {"errors": error.errors(include_url=False)},
                )
            )
        except (ScenarioDataError, RunApiError) as error:
            return _error_response(error)

    @router.get("/runs")
    async def list_runs(
        limit: str = "20",
        offset: str = "0",
        status: str | None = None,
    ):
        try:
            parsed_limit = int(limit)
            parsed_offset = int(offset)
            if not 1 <= parsed_limit <= 100 or parsed_offset < 0:
                raise ValueError
            if status is not None and status not in {
                "queued",
                "running",
                "paused",
                "completed",
                "failed",
            }:
                raise ValueError
            return await service.list_runs(
                limit=parsed_limit,
                offset=parsed_offset,
                status=status,
            )
        except (TypeError, ValueError):
            return _error_response(RunValidationError("查询参数不合法"))

    @router.get("/runs/{run_id}")
    async def get_run(run_id: str):
        try:
            return await service.get_run(run_id)
        except RunApiError as error:
            return _error_response(error)

    return router


def _error_response(error: ScenarioDataError | RunApiError) -> JSONResponse:
    status_code = getattr(error, "status_code", None)
    if status_code is None:
        status_code = {
            "NOT_FOUND": 404,
            "VALIDATION_ERROR": 422,
            "RUN_ALREADY_ACTIVE": 409,
        }.get(error.code, 500)
    envelope = ApiError(
        error=ApiErrorBody(
            code=error.code,
            message=error.message,
            details=error.details,
            trace_id=None,
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=envelope.model_dump(mode="json"),
    )


_SERVER_ROOT = Path(__file__).resolve().parents[3]
_database_path = Path(os.environ.get("PORT_AGENT_APP_DB", _SERVER_ROOT / "app.db"))
_database = Database(_database_path)
_service = RunService(
    ScenarioService(_SERVER_ROOT / "data" / "scenarios"),
    _database,
    DatabaseWriter(_database),
)


def get_default_run_service() -> RunService:
    """Return the process-wide run service for discovered strategy composition."""
    return _service


router = create_router(_service)
ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="module-03-run-api-frontend",
    router=router,
    prefix="/api/v1",
)
