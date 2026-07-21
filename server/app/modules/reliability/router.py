import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Header
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.config import Settings
from app.core.contracts import ApiError, ApiErrorBody
from app.core.model_client import OpenAICompatibleClient
from app.core.router_registry import RouterDescriptor
from app.modules.concessions_fallback import build_runtime
from app.modules.run_api_frontend.router import get_default_run_service

from .checkpoint import CheckpointAdapter
from .recovery import ResumeCoordinator, RunNotResumableError, StartupRecoveryCoordinator
from .replay import ReplayLoader, ReplayNotFoundError
from .runner import ReliabilityRunner, register_reliability_provider
from .sse import SseBroker


_SERVER_ROOT = Path(__file__).resolve().parents[3]
_app_db_setting = os.environ.get("PORT_AGENT_APP_DB")
_storage_dir = Path(_app_db_setting).parent if _app_db_setting else _SERVER_ROOT
_checkpoint_path = Path(
    os.environ.get("PORT_AGENT_CHECKPOINT_DB", _storage_dir / "checkpoints.db")
)
_run_service = get_default_run_service()
_checkpoints = CheckpointAdapter(_checkpoint_path)
_runner = ReliabilityRunner(
    checkpoint_adapter=_checkpoints,
    runtime_factory=lambda client: build_runtime(
        _run_service.persistence, _run_service.events, client
    ),
    model_client=OpenAICompatibleClient(Settings()),
    clock=__import__("time").monotonic,
)
register_reliability_provider(_run_service, _runner)


@asynccontextmanager
async def lifespan(_application):
    await _run_service.start()
    await _checkpoints.start()
    await StartupRecoveryCoordinator(_run_service).scan()
    try:
        yield
    finally:
        await _checkpoints.stop()


def create_router(runs, broker, resume, replay, *, lifespan) -> APIRouter:
    router = APIRouter(lifespan=lifespan)

    @router.get("/runs/{run_id}/events")
    async def stream_events(
        run_id: str,
        last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    ):
        try:
            cursor = int(last_event_id) if last_event_id is not None else 0
            if cursor < 0:
                raise ValueError
        except (TypeError, ValueError):
            return _error_response("VALIDATION_ERROR", "invalid Last-Event-ID", 422)
        try:
            await runs.get_run(run_id)
        except Exception as error:
            if getattr(error, "code", None) == "NOT_FOUND":
                return _error_response("NOT_FOUND", "run not found", 404)
            raise
        return StreamingResponse(
            broker.stream(run_id, cursor), media_type="text/event-stream"
        )

    @router.post("/runs/{run_id}/resume", status_code=202)
    async def resume_run(run_id: str):
        try:
            return await resume.resume(run_id)
        except RunNotResumableError as error:
            return _error_response(
                error.code,
                "run is not resumable",
                409,
                {"reason": error.reason},
            )
        except Exception as error:
            if getattr(error, "code", None) == "NOT_FOUND":
                return _error_response("NOT_FOUND", "run not found", 404)
            raise

    @router.get("/runs/{run_id}/replay")
    async def replay_run(run_id: str):
        try:
            return await replay.load(run_id)
        except ReplayNotFoundError:
            return _error_response("NOT_FOUND", "replay not found", 404)
        except Exception as error:
            if getattr(error, "code", None) == "NOT_FOUND":
                return _error_response("NOT_FOUND", "run not found", 404)
            raise

    return router


def _error_response(code: str, message: str, status: int, details=None) -> JSONResponse:
    envelope = ApiError(
        error=ApiErrorBody(
            code=code,
            message=message,
            details=details,
            trace_id=None,
        )
    )
    return JSONResponse(status_code=status, content=envelope.model_dump(mode="json"))


router = create_router(
    _run_service,
    SseBroker(_run_service),
    ResumeCoordinator(_run_service, _checkpoints),
    ReplayLoader(_run_service),
    lifespan=lifespan,
)
ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="module-08-reliability",
    router=router,
    prefix="/api/v1",
)
