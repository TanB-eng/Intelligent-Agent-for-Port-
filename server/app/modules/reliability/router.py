import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter

from app.core.config import Settings
from app.core.model_client import OpenAICompatibleClient
from app.core.router_registry import RouterDescriptor
from app.modules.concessions_fallback import build_runtime
from app.modules.run_api_frontend.router import get_default_run_service

from .checkpoint import CheckpointAdapter
from .recovery import StartupRecoveryCoordinator
from .runner import ReliabilityRunner, register_reliability_provider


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
    await _checkpoints.start()
    await StartupRecoveryCoordinator(_run_service).scan()
    try:
        yield
    finally:
        await _checkpoints.stop()


router = APIRouter(lifespan=lifespan)
ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="module-08-reliability",
    router=router,
    prefix="/api/v1",
)
