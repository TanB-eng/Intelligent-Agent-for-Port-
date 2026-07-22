from contextlib import asynccontextmanager

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.contracts import ApiError, ApiErrorBody
from app.core.router_registry import RouterDescriptor
from app.modules.run_api_frontend.router import get_default_run_service

from .models import EvaluationReport
from .persistence import EvaluationRepository
from .service import EvaluationReportNotFound, EvaluationReportService


_run_service = get_default_run_service()
_repository = EvaluationRepository(_run_service.persistence)
_service = EvaluationReportService(_repository)


@asynccontextmanager
async def lifespan(_application):
    await _run_service.start()
    await _repository.initialize()
    yield


def create_router(service, *, lifespan=None) -> APIRouter:
    router = APIRouter(lifespan=lifespan)

    @router.get("/evaluations/latest", response_model=EvaluationReport)
    async def latest_evaluation():
        try:
            return await service.latest()
        except EvaluationReportNotFound:
            envelope = ApiError(
                error=ApiErrorBody(
                    code="NOT_FOUND",
                    message="evaluation report not found",
                    details=None,
                    trace_id=None,
                )
            )
            return JSONResponse(
                status_code=404,
                content=envelope.model_dump(mode="json"),
            )

    return router


router = create_router(_service, lifespan=lifespan)
ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="module-09-evaluation",
    router=router,
    prefix="/api/v1",
)
