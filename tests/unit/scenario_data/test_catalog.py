from pathlib import Path

from app.modules.scenario_data import ScenarioService

from test_freezing import structural_pressure


SCENARIO_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
)


def test_catalog_contains_exact_versioned_scenario_set() -> None:
    files = sorted(SCENARIO_DIRECTORY.glob("*.json"))
    service = ScenarioService(SCENARIO_DIRECTORY)
    summaries = service.list_scenarios()

    assert len(files) == 34
    assert files[-1].name == "regression-manifest.json"
    assert len(summaries) == 33
    assert len({summary.scenario_id for summary in summaries}) == 33
    assert [summary.scenario_id for summary in summaries] == sorted(
        summary.scenario_id for summary in summaries
    )
    assert sum(summary.preset_kind == "basic" for summary in summaries) == 1
    assert sum(summary.preset_kind == "competition" for summary in summaries) == 1
    assert sum(summary.preset_kind == "pressure" for summary in summaries) == 1
    assert sum(summary.preset_kind == "regression" for summary in summaries) == 30


def test_every_default_snapshot_is_valid_and_hash_stable() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)

    for summary in service.list_scenarios():
        first = service.get_scenario(summary.scenario_id)
        second = service.get_scenario(summary.scenario_id)
        assert first == second
        assert len(first.snapshot_hash) == 64


def test_competition_preset_has_only_structural_soft_pressure() -> None:
    service = ScenarioService(SCENARIO_DIRECTORY)

    snapshot = service.get_scenario("competition-main")
    result = structural_pressure(snapshot)

    assert result is not None
    assert result["desired_crane_count"] > result["effective_capacity"]
    assert set(result) == {
        "vessel_ids",
        "overlap_start",
        "overlap_end",
        "desired_crane_count",
        "effective_capacity",
    }


def test_catalog_readme_declares_synthetic_non_solving_scope() -> None:
    readme = (SCENARIO_DIRECTORY / "README.md").read_text(encoding="utf-8")

    assert "合成" in readme
    assert "desired_recovery_window" in readme
    assert "不用于调度" in readme
