from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.core.config import Settings
from app.core.contracts import ApiError, ApiErrorBody
from app.core.model_client import OpenAICompatibleClient
from app.core.router_registry import RouterDescriptor
from app.modules.scenario_data import ScenarioDataError, ScenarioService

from .errors import EventParseError, EventParseValidationError
from .models import ParseEventRequest, ParsedEvent
from .service import EventParseService


_SERVER_ROOT = Path(__file__).resolve().parents[3]
_service = EventParseService(
    ScenarioService(_SERVER_ROOT / "data" / "scenarios"),
    OpenAICompatibleClient(Settings()),
)


def get_event_parse_service() -> EventParseService:
    return _service


def create_router() -> APIRouter:
    router = APIRouter()

    @router.post("/events/parse", response_model=ParsedEvent)
    async def parse_event(
        payload: dict,
        service: Annotated[EventParseService, Depends(get_event_parse_service)],
    ):
        try:
            request = ParseEventRequest.model_validate(payload)
            return await service.parse(request)
        except ValidationError as error:
            return _error_response(
                EventParseValidationError(
                    "请求参数不合法",
                    {"errors": error.errors(include_url=False)},
                )
            )
        except (ScenarioDataError, EventParseError) as error:
            return _error_response(error)

    return router


def _error_response(error: ScenarioDataError | EventParseError) -> JSONResponse:
    status_code = getattr(error, "status_code", None)
    if status_code is None:
        status_code = {
            "NOT_FOUND": 404,
            "VALIDATION_ERROR": 422,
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


router = create_router()
ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="module-07-event-parse",
    router=router,
    prefix="/api/v1",
)
