from typing import Annotated, Any, Literal

from pydantic import Field, StrictStr, field_validator, model_validator

from app.core.contracts import ContractModel
from app.modules.scenario_data.models import EntityId, ScenarioOverrides


EventText = Annotated[StrictStr, Field(min_length=1, max_length=1000)]
WarningText = Annotated[StrictStr, Field(min_length=1, max_length=200)]
Warnings = Annotated[tuple[WarningText, ...], Field(max_length=10)]
ModelVersion = Annotated[StrictStr, Field(min_length=1, max_length=100)]


class ParseEventRequest(ContractModel):
    scenario_id: EntityId
    event_text: EventText

    @field_validator("event_text", mode="before")
    @classmethod
    def trim_event_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class RawParsedEvent(ContractModel):
    event_type: Literal["TYPHOON_CLOSURE"]
    suggested_overrides: ScenarioOverrides
    warnings: Warnings

    @model_validator(mode="before")
    @classmethod
    def reject_duplicate_closed_berths(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        overrides = value.get("suggested_overrides")
        if not isinstance(overrides, dict):
            return value
        berth_ids = overrides.get("closed_berth_ids")
        if isinstance(berth_ids, (list, tuple)) and len(berth_ids) != len(
            set(berth_ids)
        ):
            raise ValueError("closed_berth_ids contains duplicates")
        return value


class ParsedEvent(ContractModel):
    scenario_id: EntityId
    event_type: Literal["TYPHOON_CLOSURE"]
    suggested_overrides: ScenarioOverrides
    warnings: Warnings
    source: Literal["model_suggestion"] = "model_suggestion"
    model_version: ModelVersion
    prompt_version: Literal["event-parse-v1"] = "event-parse-v1"
