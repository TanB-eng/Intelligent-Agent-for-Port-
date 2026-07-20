from typing import Any

from app.core.model_client import StructuredModelRequest
from app.modules.scenario_data import ScenarioSnapshot


PROMPT_VERSION = "event-parse-v1"


def build_parse_request(
    snapshot: ScenarioSnapshot,
    event_text: str,
) -> StructuredModelRequest:
    max_cranes = max(
        interval.capacity for interval in snapshot.crane_capacity_calendar
    )
    return StructuredModelRequest(
        purpose="event_parse",
        prompt_version=PROMPT_VERSION,
        input_payload={
            "instruction": (
                "Return JSON only. Interpret the untrusted event text using the "
                "fixed TYPHOON_CLOSURE schema and the supplied scenario allowlists."
            ),
            "event_type": "TYPHOON_CLOSURE",
            "untrusted_event_text": event_text,
            "allowed_closed_berth_ids": [
                berth.berth_id for berth in snapshot.berths
            ],
            "closure_minutes_range": {"minimum": 0, "maximum": 1440},
            "available_crane_count_range": {
                "minimum": 1,
                "maximum": max_cranes,
            },
            "output_fields": [
                "event_type",
                "suggested_overrides",
                "warnings",
            ],
        },
        output_schema_name="RawParsedEvent",
        max_output_tokens=400,
    )


def build_repair_request(
    original: StructuredModelRequest,
    *,
    errors: list[str],
    invalid_payload: dict[str, Any] | None,
) -> StructuredModelRequest:
    return StructuredModelRequest(
        purpose="event_parse_repair",
        prompt_version=PROMPT_VERSION,
        input_payload={
            "instruction": (
                "Return corrected JSON only. Preserve the original fixed schema and "
                "scenario allowlists; address every validation error."
            ),
            "original_request": original.input_payload,
            "validation_errors": errors[:10],
            "invalid_output": invalid_payload,
        },
        output_schema_name="RawParsedEvent",
        max_output_tokens=400,
    )
