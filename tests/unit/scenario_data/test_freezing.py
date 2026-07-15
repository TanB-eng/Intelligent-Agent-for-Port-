from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.modules.scenario_data import ScenarioDataError, ScenarioOverrides, ScenarioService
from app.modules.scenario_data.calendars import compile_capacity_calendar
from app.modules.scenario_data.models import ResourceCapacityInterval

from factories import scenario_payload
from test_service import write_scenario


def service_for(tmp_path: Path, payload: dict[str, object] | None = None) -> ScenarioService:
    write_scenario(tmp_path, payload or scenario_payload())
    return ScenarioService(tmp_path)


def test_compiler_extends_terminal_capacity_to_effective_endpoint() -> None:
    base = (
        ResourceCapacityInterval(start_minute=0, end_minute=600, capacity=4),
        ResourceCapacityInterval(start_minute=600, end_minute=4320, capacity=3),
    )

    compiled = compile_capacity_calendar(
        base,
        horizon=4800,
        closure_minutes=480,
        capacity_ceiling=2,
    )

    assert [interval.model_dump() for interval in compiled] == [
        {"start_minute": 0, "end_minute": 480, "capacity": 0},
        {"start_minute": 480, "end_minute": 4800, "capacity": 2},
    ]


def test_overrides_compile_and_coalesce_complete_calendars(tmp_path: Path) -> None:
    payload = scenario_payload(
        crane_capacity_calendar=[
            {"start_minute": 0, "end_minute": 600, "capacity": 4},
            {"start_minute": 600, "end_minute": 4320, "capacity": 3},
        ]
    )
    payload["berths"].append(
        {
            "berth_id": "berth-2",
            "name": "Berth 2",
            "compatible_vessel_ids": [],
            "availability": [
                {"start_minute": 0, "end_minute": 4320, "capacity": 1}
            ],
        }
    )
    service = service_for(tmp_path, payload)

    snapshot = service.freeze_snapshot(
        "basic",
        ScenarioOverrides(
            closure_minutes=480,
            closed_berth_ids=("berth-1",),
            available_crane_count=2,
        ),
    )

    assert [interval.model_dump() for interval in snapshot.crane_capacity_calendar] == [
        {"start_minute": 0, "end_minute": 480, "capacity": 0},
        {"start_minute": 480, "end_minute": 4800, "capacity": 2},
    ]
    assert [interval.model_dump() for interval in snapshot.berths[0].availability] == [
        {"start_minute": 0, "end_minute": 4800, "capacity": 0}
    ]
    assert [interval.model_dump() for interval in snapshot.berths[1].availability] == [
        {"start_minute": 0, "end_minute": 480, "capacity": 0},
        {"start_minute": 480, "end_minute": 4800, "capacity": 1},
    ]
    assert snapshot.planning_horizon_minutes == 4320
    assert snapshot.snapshot_schema_version == "1.2"


def test_null_override_values_resolve_to_defaults(tmp_path: Path) -> None:
    service = service_for(tmp_path)

    snapshot = service.freeze_snapshot(
        "basic",
        ScenarioOverrides(
            closure_minutes=None,
            closed_berth_ids=(),
            available_crane_count=None,
        ),
    )

    assert snapshot.overrides == ScenarioOverrides(
        closure_minutes=0,
        closed_berth_ids=(),
        available_crane_count=4,
    )
    assert snapshot.crane_capacity_calendar[-1].end_minute == 4320


def test_corrected_snapshot_uses_schema_version_1_2(tmp_path: Path) -> None:
    snapshot = service_for(tmp_path).get_scenario("basic")

    assert snapshot.snapshot_schema_version == "1.2"


def test_invalid_override_returns_no_partial_snapshot(tmp_path: Path) -> None:
    service = service_for(tmp_path)

    with pytest.raises(ScenarioDataError) as captured:
        service.freeze_snapshot(
            "basic",
            ScenarioOverrides(
                closure_minutes=0,
                closed_berth_ids=("missing",),
                available_crane_count=4,
            ),
        )

    assert captured.value.code == "VALIDATION_ERROR"


def test_freezing_does_not_mutate_source_and_snapshot_is_deeply_frozen(
    tmp_path: Path,
) -> None:
    payload = scenario_payload()
    original = deepcopy(payload)
    service = service_for(tmp_path, payload)

    first = service.freeze_snapshot(
        "basic",
        ScenarioOverrides(
            closure_minutes=480,
            closed_berth_ids=(),
            available_crane_count=2,
        ),
    )
    second = service.get_scenario("basic")

    assert payload == original
    assert first.crane_capacity_calendar != second.crane_capacity_calendar
    with pytest.raises(ValidationError):
        first.berths[0].name = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        first.vessels[0] = first.vessels[0]  # type: ignore[index]


def structural_pressure(snapshot: object) -> dict[str, object] | None:
    vessels = snapshot.vessels  # type: ignore[attr-defined]
    for index, left in enumerate(vessels):
        for right in vessels[index + 1 :]:
            overlap_start = max(
                left.desired_recovery_window.start_minute,
                right.desired_recovery_window.start_minute,
                snapshot.overrides.closure_minutes,  # type: ignore[attr-defined]
            )
            overlap_end = min(
                left.desired_recovery_window.end_minute,
                right.desired_recovery_window.end_minute,
            )
            if overlap_start >= overlap_end:
                continue
            demand = left.desired_crane_count + right.desired_crane_count
            for interval in snapshot.crane_capacity_calendar:  # type: ignore[attr-defined]
                if max(overlap_start, interval.start_minute) < min(
                    overlap_end, interval.end_minute
                ) and demand > interval.capacity:
                    return {
                        "vessel_ids": (left.vessel_id, right.vessel_id),
                        "overlap_start": overlap_start,
                        "overlap_end": overlap_end,
                        "desired_crane_count": demand,
                        "effective_capacity": interval.capacity,
                    }
    return None


def test_structural_pressure_predicate_uses_only_raw_integer_inputs(
    tmp_path: Path,
) -> None:
    payload = scenario_payload(
        preset_kind="competition",
        default_closure_minutes=480,
    )
    payload["vessels"][0]["desired_recovery_window"] = {
        "start_minute": 480,
        "end_minute": 720,
    }
    payload["vessels"][0]["desired_crane_count"] = 3
    second_vessel = deepcopy(payload["vessels"][0])
    second_vessel.update(
        {
            "vessel_id": "vessel-2",
            "name": "Vessel 2",
            "original_start_minute": 180,
            "original_end_minute": 240,
            "desired_recovery_window": {"start_minute": 540, "end_minute": 780},
            "desired_crane_count": 2,
        }
    )
    payload["vessels"].append(second_vessel)
    second_cargo = deepcopy(payload["cargo_batches"][0])
    second_cargo.update({"cargo_batch_id": "cargo-2", "vessel_id": "vessel-2"})
    payload["cargo_batches"].append(second_cargo)

    snapshot = service_for(tmp_path, payload).get_scenario("basic")
    result = structural_pressure(snapshot)

    assert result == {
        "vessel_ids": ("vessel-1", "vessel-2"),
        "overlap_start": 540,
        "overlap_end": 720,
        "desired_crane_count": 5,
        "effective_capacity": 4,
    }
    assert set(result or {}) == {
        "vessel_ids",
        "overlap_start",
        "overlap_end",
        "desired_crane_count",
        "effective_capacity",
    }
