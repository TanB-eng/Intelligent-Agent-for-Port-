import json
from pathlib import Path

import pytest

from app.modules.scenario_data import (
    ScenarioDataError,
    ScenarioOverrides,
    ScenarioService,
    ScenarioSnapshot,
)

from factories import scenario_payload


def write_scenario(directory: Path, payload: dict[str, object]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{payload['scenario_id']}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_service_lists_summaries_in_scenario_id_order(tmp_path: Path) -> None:
    write_scenario(tmp_path, scenario_payload(scenario_id="z-last", name="Z"))
    write_scenario(tmp_path, scenario_payload(scenario_id="a-first", name="A"))

    service = ScenarioService(tmp_path)

    summaries = service.list_scenarios()
    assert isinstance(summaries, tuple)
    assert [summary.scenario_id for summary in summaries] == ["a-first", "z-last"]


def test_get_scenario_returns_default_frozen_snapshot(tmp_path: Path) -> None:
    write_scenario(tmp_path, scenario_payload())
    service = ScenarioService(tmp_path)

    snapshot = service.get_scenario("basic")

    assert isinstance(snapshot, ScenarioSnapshot)
    assert snapshot.overrides == ScenarioOverrides(
        closure_minutes=0,
        closed_berth_ids=(),
        available_crane_count=4,
    )
    assert len(snapshot.snapshot_hash) == 64


def test_unknown_scenario_raises_not_found_with_safe_details(tmp_path: Path) -> None:
    write_scenario(tmp_path, scenario_payload())
    service = ScenarioService(tmp_path)

    with pytest.raises(ScenarioDataError) as captured:
        service.get_scenario("missing")

    assert captured.value.code == "NOT_FOUND"
    assert captured.value.details == {"scenario_id": "missing"}


def test_invalid_stored_scenario_raises_validation_error(tmp_path: Path) -> None:
    payload = scenario_payload()
    payload["vessels"][0]["workload_teu"] = 11
    write_scenario(tmp_path, payload)

    with pytest.raises(ScenarioDataError) as captured:
        ScenarioService(tmp_path)

    assert captured.value.code == "VALIDATION_ERROR"
    assert captured.value.details is not None
    assert captured.value.details["source"] == "basic.json"
