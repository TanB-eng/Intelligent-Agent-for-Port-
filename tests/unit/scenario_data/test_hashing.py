import math
from copy import deepcopy
from pathlib import Path

import pytest

from app.modules.scenario_data import (
    Berth,
    ScenarioDataError,
    ScenarioOverrides,
    ScenarioService,
    canonical_json_sha256,
)

from factories import scenario_payload
from test_service import write_scenario


def test_object_order_and_unicode_nfc_are_canonical() -> None:
    composed = {"b": [1, True, None], "a": "é"}
    decomposed = {"a": "e\u0301", "b": [1, True, None]}

    assert canonical_json_sha256(composed) == canonical_json_sha256(decomposed)
    assert canonical_json_sha256(composed) == (
        "170409917e32971e79e71df2c0a04cc84c3c089ef0c7c2a94dbde72cafebd52d"
    )


def test_array_order_is_preserved() -> None:
    assert canonical_json_sha256(["a", "b"]) != canonical_json_sha256(["b", "a"])


def test_only_declared_id_sets_are_sorted_and_deduplicated() -> None:
    overrides = ScenarioOverrides(
        closure_minutes=0,
        closed_berth_ids=("berth-z", "berth-a", "berth-z"),
        available_crane_count=1,
    )
    berth = Berth(
        berth_id="berth-1",
        name="Berth 1",
        compatible_vessel_ids=("vessel-z", "vessel-a", "vessel-z"),
        availability=({"start_minute": 0, "end_minute": 4320, "capacity": 1},),
    )

    assert overrides.closed_berth_ids == ("berth-a", "berth-z")
    assert berth.compatible_vessel_ids == ("vessel-a", "vessel-z")


def test_boolean_and_integer_have_distinct_canonical_encodings() -> None:
    assert canonical_json_sha256(True) != canonical_json_sha256(1)


@pytest.mark.parametrize("value", [1.5, math.nan, math.inf, -math.inf])
def test_float_is_rejected_at_any_depth(value: float) -> None:
    with pytest.raises(ScenarioDataError) as captured:
        canonical_json_sha256({"nested": [value]})

    assert captured.value.code == "VALIDATION_ERROR"


def test_unsupported_value_is_rejected() -> None:
    with pytest.raises(ScenarioDataError) as captured:
        canonical_json_sha256({"unsupported": object()})

    assert captured.value.code == "VALIDATION_ERROR"


def test_normalized_key_collision_is_rejected() -> None:
    with pytest.raises(ScenarioDataError) as captured:
        canonical_json_sha256({"é": 1, "e\u0301": 2})

    assert captured.value.code == "VALIDATION_ERROR"


def build_snapshot(directory: Path, **updates: object):
    write_scenario(directory, scenario_payload(**updates))
    return ScenarioService(directory).get_scenario("basic")


def test_scenario_start_anchor_is_excluded_from_snapshot_hash(tmp_path: Path) -> None:
    first = build_snapshot(tmp_path / "first")
    second = build_snapshot(
        tmp_path / "second", scenario_start_at="2030-01-01T00:00:00Z"
    )

    assert first.scenario_start_at != second.scenario_start_at
    assert first.snapshot_hash == second.snapshot_hash


def test_corrected_positive_closure_snapshot_hash_is_golden(tmp_path: Path) -> None:
    write_scenario(tmp_path, scenario_payload())
    snapshot = ScenarioService(tmp_path).freeze_snapshot(
        "basic",
        ScenarioOverrides(
            closure_minutes=480,
            closed_berth_ids=(),
            available_crane_count=2,
        ),
    )

    assert snapshot.snapshot_schema_version == "1.2"
    assert snapshot.planning_horizon_minutes == 4320
    assert snapshot.overrides.closure_minutes == 480
    assert snapshot.crane_capacity_calendar[-1].end_minute == 4800
    assert snapshot.snapshot_hash == (
        "518f8b52ba84517c00044e4c771999d3040a7d0b6778bff6579a8be0f7325afb"
    )

    hash_payload = snapshot.model_dump(
        mode="json", exclude={"scenario_start_at", "snapshot_hash"}
    )
    assert canonical_json_sha256(hash_payload) == snapshot.snapshot_hash

    for path, changed_value in (
        (("snapshot_schema_version",), "1.1"),
        (("overrides", "closure_minutes"), 481),
        (("planning_horizon_minutes",), 4319),
        (("crane_capacity_calendar", -1, "end_minute"), 4799),
    ):
        changed_payload = deepcopy(hash_payload)
        target = changed_payload
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = changed_value
        assert canonical_json_sha256(changed_payload) != snapshot.snapshot_hash


@pytest.mark.parametrize(
    "updates",
    [
        {"scenario_version": "1.0.1"},
        {"crane_rate_teu_per_hour": 21},
        {
            "cost_parameters": {
                "delay_cost_cents_per_minute": 101,
                "miss_penalty_cents_per_teu": 10000,
                "berth_change_cost_cents": 50000,
            }
        },
    ],
)
def test_contracted_business_fields_participate_in_snapshot_hash(
    tmp_path: Path,
    updates: dict[str, object],
) -> None:
    baseline = build_snapshot(tmp_path / "baseline")
    changed = build_snapshot(tmp_path / "changed", **updates)

    assert baseline.snapshot_hash != changed.snapshot_hash


def test_desired_soft_demand_participates_in_snapshot_hash(tmp_path: Path) -> None:
    changed_payload = scenario_payload()
    changed_payload["vessels"][0]["desired_crane_count"] = 3

    baseline = build_snapshot(tmp_path / "baseline")
    write_scenario(tmp_path / "changed", changed_payload)
    changed = ScenarioService(tmp_path / "changed").get_scenario("basic")

    assert baseline.snapshot_hash != changed.snapshot_hash
