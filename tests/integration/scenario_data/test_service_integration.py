import json
import shutil
from pathlib import Path

import pytest

from app.modules.scenario_data import (
    ScenarioDataError,
    ScenarioOverrides,
    ScenarioService,
)


SCENARIO_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
)


def test_named_manifest_sidecar_is_not_loaded_as_a_scenario(tmp_path: Path) -> None:
    shutil.copy2(SCENARIO_DIRECTORY / "basic-default.json", tmp_path)
    (tmp_path / "regression-manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": "1.0",
                "intent_counts": {
                    "conflict": 0,
                    "no-conflict": 0,
                    "scarcity": 0,
                    "infeasible": 0,
                },
                "scenarios": [],
            }
        ),
        encoding="utf-8",
    )

    service = ScenarioService(tmp_path)

    assert [item.scenario_id for item in service.list_scenarios()] == [
        "basic-default"
    ]


def test_manifest_exclusion_does_not_hide_invalid_scenario_json(
    tmp_path: Path,
) -> None:
    (tmp_path / "regression-manifest.json").write_text("{}", encoding="utf-8")
    (tmp_path / "scenario-invalid.json").write_text("{}", encoding="utf-8")

    with pytest.raises(ScenarioDataError) as captured:
        ScenarioService(tmp_path)

    assert captured.value.code == "VALIDATION_ERROR"
    assert captured.value.details["source"] == "scenario-invalid.json"


def test_repository_catalog_list_get_and_freeze_are_consistent() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)

    summaries = service.list_scenarios()
    default_snapshot = service.get_scenario("competition-main")
    overridden = service.freeze_snapshot(
        "competition-main",
        ScenarioOverrides(
            closure_minutes=600,
            closed_berth_ids=("berth-c2",),
            available_crane_count=2,
        ),
    )
    default_again = service.get_scenario("competition-main")

    assert len(summaries) == 33
    assert default_snapshot == default_again
    assert overridden.snapshot_hash != default_snapshot.snapshot_hash
    assert overridden.overrides.closure_minutes == 600
    assert overridden.berths[1].availability[0].capacity == 0


def test_all_presets_end_after_the_post_reopening_horizon() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)
    preset_ids = (
        "basic-default",
        "competition-main",
        "pressure-crane-reduction",
    )

    for scenario_id in preset_ids:
        snapshot = service.get_scenario(scenario_id)
        expected_end = (
            snapshot.overrides.closure_minutes
            + snapshot.planning_horizon_minutes
        )
        assert snapshot.crane_capacity_calendar[-1].end_minute == expected_end
        assert all(
            berth.availability[-1].end_minute == expected_end
            for berth in snapshot.berths
        )


def test_service_registers_no_http_or_persistence_surface() -> None:
    from app.core.config import Settings
    from app.main import create_app

    module_directory = (
        Path(__file__).resolve().parents[3]
        / "server"
        / "app"
        / "modules"
        / "scenario_data"
    )

    app = create_app(Settings(_env_file=None))

    assert all(
        not getattr(route, "path", "").startswith("/api/v1/scenarios")
        for route in app.routes
    )
    assert not (module_directory / "repository.py").exists()
    assert not (module_directory / "tables.py").exists()
