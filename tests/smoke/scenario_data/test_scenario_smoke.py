from pathlib import Path

from app.modules.scenario_data import ScenarioService


SCENARIO_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
)


def test_all_scenarios_load_and_presets_freeze_deterministically() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)
    summaries = service.list_scenarios()

    assert len(summaries) == 33
    preset_ids = {
        summary.scenario_id
        for summary in summaries
        if summary.preset_kind != "regression"
    }
    assert preset_ids == {
        "basic-default",
        "competition-main",
        "pressure-crane-reduction",
    }
    for scenario_id in sorted(preset_ids):
        first = service.get_scenario(scenario_id)
        second = service.get_scenario(scenario_id)
        assert first == second
        assert first.snapshot_hash == second.snapshot_hash
        expected_end = (
            first.overrides.closure_minutes + first.planning_horizon_minutes
        )
        assert first.crane_capacity_calendar[-1].end_minute == expected_end
        assert all(
            berth.availability[-1].end_minute == expected_end
            for berth in first.berths
        )
