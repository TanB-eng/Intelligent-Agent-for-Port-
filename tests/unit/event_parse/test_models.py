import importlib

import pytest
from pydantic import ValidationError


def event_models():
    try:
        return importlib.import_module("app.modules.event_parse.models")
    except ModuleNotFoundError:
        pytest.fail("Module 07 event_parse models are not implemented")


def valid_raw_payload() -> dict:
    return {
        "event_type": "TYPHOON_CLOSURE",
        "suggested_overrides": {
            "closure_minutes": 480,
            "closed_berth_ids": ["berth-c1"],
            "available_crane_count": 4,
        },
        "warnings": [],
    }


def test_parse_request_trims_text_and_forbids_unknown_fields() -> None:
    models = event_models()

    request = models.ParseEventRequest(
        scenario_id="competition-main",
        event_text="  台风封港8小时  ",
    )

    assert request.event_text == "台风封港8小时"
    with pytest.raises(ValidationError):
        models.ParseEventRequest(
            scenario_id="competition-main",
            event_text="台风",
            extra_value=True,
        )


@pytest.mark.parametrize("event_text", ["   ", "x" * 1001])
def test_parse_request_rejects_blank_or_oversized_text(event_text: str) -> None:
    models = event_models()

    with pytest.raises(ValidationError):
        models.ParseEventRequest(
            scenario_id="competition-main",
            event_text=event_text,
        )


def test_raw_output_is_closed_and_rejects_duplicate_berths() -> None:
    models = event_models()
    duplicate = valid_raw_payload()
    duplicate["suggested_overrides"]["closed_berth_ids"] = [
        "berth-c1",
        "berth-c1",
    ]

    with pytest.raises(ValidationError):
        models.RawParsedEvent.model_validate(duplicate)

    extra = valid_raw_payload() | {"run_strategy": "multi_agent"}
    with pytest.raises(ValidationError):
        models.RawParsedEvent.model_validate(extra)


def test_raw_output_bounds_warnings_and_event_type() -> None:
    models = event_models()

    wrong_type = valid_raw_payload() | {"event_type": "PORT_FIRE"}
    with pytest.raises(ValidationError):
        models.RawParsedEvent.model_validate(wrong_type)

    too_many = valid_raw_payload() | {"warnings": ["缺失"] * 11}
    with pytest.raises(ValidationError):
        models.RawParsedEvent.model_validate(too_many)

    too_long = valid_raw_payload() | {"warnings": ["x" * 201]}
    with pytest.raises(ValidationError):
        models.RawParsedEvent.model_validate(too_long)


def test_public_response_owns_scenario_and_provenance_fields() -> None:
    models = event_models()
    raw = models.RawParsedEvent.model_validate(valid_raw_payload())

    parsed = models.ParsedEvent(
        scenario_id="competition-main",
        event_type=raw.event_type,
        suggested_overrides=raw.suggested_overrides,
        warnings=raw.warnings,
        model_version="deepseek-chat-2026-07",
    )

    assert parsed.model_dump(mode="json") == {
        "scenario_id": "competition-main",
        "event_type": "TYPHOON_CLOSURE",
        "suggested_overrides": {
            "closure_minutes": 480,
            "closed_berth_ids": ["berth-c1"],
            "available_crane_count": 4,
        },
        "warnings": [],
        "source": "model_suggestion",
        "model_version": "deepseek-chat-2026-07",
        "prompt_version": "event-parse-v1",
    }

    with pytest.raises(ValidationError):
        models.ParsedEvent(
            scenario_id="competition-main",
            event_type="TYPHOON_CLOSURE",
            suggested_overrides=raw.suggested_overrides,
            warnings=(),
            model_version="x" * 101,
        )
