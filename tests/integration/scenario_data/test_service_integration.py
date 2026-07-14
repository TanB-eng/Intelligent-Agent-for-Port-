from pathlib import Path

from app.modules.scenario_data import ScenarioOverrides, ScenarioService


SCENARIO_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
)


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
