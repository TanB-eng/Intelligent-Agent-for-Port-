from copy import deepcopy

import pytest
from pydantic import ValidationError

from app.modules.scenario_data import ScenarioDefinition

from factories import scenario_payload


def validation_message(payload: dict[str, object]) -> str:
    with pytest.raises(ValidationError) as captured:
        ScenarioDefinition.model_validate(payload)
    return str(captured.value)


def test_valid_scenario_definition_is_strict_and_frozen() -> None:
    definition = ScenarioDefinition.model_validate(scenario_payload())

    assert definition.scenario_id == "basic"
    assert definition.vessels[0].original_end_minute == 120
    assert definition.cargo_batches[0].connection_deadline_minute is None
    with pytest.raises(ValidationError):
        definition.scenario_id = "changed"  # type: ignore[misc]


def test_unknown_field_is_rejected() -> None:
    payload = scenario_payload(unexpected=True)

    assert "unexpected" in validation_message(payload)


def test_non_integer_business_number_is_rejected() -> None:
    payload = scenario_payload()
    payload["planning_horizon_minutes"] = 4320.0

    assert "planning_horizon_minutes" in validation_message(payload)


def test_scenario_start_anchor_must_be_rfc3339_utc() -> None:
    payload = scenario_payload(scenario_start_at="2026-07-15 00:00:00")

    assert "scenario_start_at" in validation_message(payload)


@pytest.mark.parametrize(
    ("mutate", "field_name"),
    [
        (
            lambda payload: payload["vessels"][0].update(
                {"original_berth_id": "missing"}
            ),
            "original_berth_id",
        ),
        (
            lambda payload: payload["cargo_batches"][0].update(
                {"vessel_id": "missing"}
            ),
            "vessel_id",
        ),
        (
            lambda payload: payload["vessels"][0].update({"workload_teu": 11}),
            "workload_teu",
        ),
        (
            lambda payload: payload["vessels"][0].update(
                {"original_end_minute": 60}
            ),
            "original_end_minute",
        ),
        (
            lambda payload: payload["vessels"][0].update(
                {"original_crane_count": 5}
            ),
            "original_crane_count",
        ),
    ],
)
def test_cross_reference_and_original_plan_errors_are_rejected(
    mutate: object,
    field_name: str,
) -> None:
    payload = scenario_payload()
    mutate(payload)  # type: ignore[operator]

    assert field_name in validation_message(payload)


@pytest.mark.parametrize("criticality", ["emergency", "cold_chain"])
def test_urgent_cargo_requires_connection_deadline(criticality: str) -> None:
    payload = scenario_payload()
    payload["cargo_batches"][0]["criticality"] = criticality

    assert "connection_deadline_minute" in validation_message(payload)


def test_unknown_cargo_criticality_is_rejected() -> None:
    payload = scenario_payload()
    payload["cargo_batches"][0]["criticality"] = "express"

    assert "criticality" in validation_message(payload)


def test_cargo_sequence_must_be_contiguous_from_zero() -> None:
    payload = scenario_payload()
    second = deepcopy(payload["cargo_batches"][0])
    second.update({"cargo_batch_id": "cargo-2", "teu": 5, "original_sequence": 2})
    payload["cargo_batches"][0]["teu"] = 5
    payload["cargo_batches"].append(second)

    assert "original_sequence" in validation_message(payload)


@pytest.mark.parametrize(
    "calendar",
    [
        [
            {"start_minute": 0, "end_minute": 2000, "capacity": 4},
            {"start_minute": 2001, "end_minute": 4320, "capacity": 4},
        ],
        [
            {"start_minute": 0, "end_minute": 2001, "capacity": 4},
            {"start_minute": 2000, "end_minute": 4320, "capacity": 4},
        ],
    ],
)
def test_resource_calendar_must_exactly_cover_horizon(
    calendar: list[dict[str, int]],
) -> None:
    payload = scenario_payload(crane_capacity_calendar=calendar)

    assert "crane_capacity_calendar" in validation_message(payload)


def test_berth_capacity_is_binary() -> None:
    payload = scenario_payload()
    payload["berths"][0]["availability"][0]["capacity"] = 2

    assert "availability" in validation_message(payload)
