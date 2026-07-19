import asyncio
from pathlib import Path

import pytest

from app.modules.scenario_data import ScenarioOverrides, ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def test_service_runs_fcfs_and_persists_golden_result(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.models import CreateRunRequest
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        service = RunService(ScenarioService(SCENARIOS), database, writer)
        await service.start()
        created = await service.create_run(
            CreateRunRequest(
                scenario_id="competition-main",
                overrides=ScenarioOverrides(
                    closure_minutes=480,
                    closed_berth_ids=(),
                    available_crane_count=4,
                ),
                strategy="fcfs",
                reference_preference_set_id=None,
            )
        )
        detail = await service.wait_for_terminal(created.run_id)
        assert detail.status == "completed"
        assert detail.feasible is True
        assert detail.selection_mode == "fcfs"
        assert detail.result is not None
        assert detail.result.metrics_hash == (
            "a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8"
        )
        assert detail.result.plan is not None
        assert detail.result.plan.policy_hash == (
            "d9ff3ffc58060f42b500e577e5a7af595e9c04240ef08c36850e7afbe510e584"
        )
        assert detail.result.plan.plan_hash == (
            "07d3d28449a754fc730984aeac049be7bb2a6c1b33365e65db6c870850f24f89"
        )
        assert detail.last_event_seq == 3
        await service.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_service_persists_infeasible_and_failed_terminal_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.modules.run_api_frontend.models import CreateRunRequest
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter
    import app.modules.run_api_frontend.service as service_module

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        service = RunService(
            ScenarioService(SCENARIOS), database, DatabaseWriter(database)
        )
        await service.start()
        infeasible_defaults = ScenarioService(SCENARIOS).get_scenario(
            "regression-27"
        ).overrides
        infeasible = await service.create_run(
            CreateRunRequest(
                scenario_id="regression-27",
                overrides=infeasible_defaults,
                strategy="fcfs",
                reference_preference_set_id=None,
            )
        )
        infeasible_detail = await service.wait_for_terminal(infeasible.run_id)
        assert infeasible_detail.status == "completed"
        assert infeasible_detail.feasible is False
        assert infeasible_detail.result is not None
        assert infeasible_detail.result.plan is None
        assert infeasible_detail.result.metrics_hash is None

        def explode(_snapshot):
            raise RuntimeError("secret raw engine failure")

        monkeypatch.setattr(service_module, "build_fcfs_policy", explode)
        failed = await service.create_run(
            CreateRunRequest(
                scenario_id="competition-main",
                overrides=ScenarioOverrides(
                    closure_minutes=480,
                    closed_berth_ids=(),
                    available_crane_count=4,
                ),
                strategy="fcfs",
                reference_preference_set_id=None,
            )
        )
        failed_detail = await service.wait_for_terminal(failed.run_id)
        assert failed_detail.status == "failed"
        assert failed_detail.failure is not None
        assert failed_detail.failure.code == "INTERNAL_ERROR"
        assert failed_detail.failure.trace_id
        assert "secret" not in failed_detail.failure.message
        assert failed_detail.last_event_seq == 3
        await service.stop()

        restarted = RunService(
            ScenarioService(SCENARIOS), database, DatabaseWriter(database)
        )
        await restarted.start()
        assert (await restarted.get_run(infeasible.run_id)).status == "completed"
        assert (await restarted.get_run(failed.run_id)).status == "failed"
        await restarted.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_service_rejects_future_strategy_before_persistence(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.errors import RunValidationError
    from app.modules.run_api_frontend.models import CreateRunRequest
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        service = RunService(ScenarioService(SCENARIOS), database, writer)
        await service.start()
        with pytest.raises(RunValidationError) as captured:
            await service.create_run(
                CreateRunRequest(
                    scenario_id="competition-main",
                    overrides=ScenarioOverrides(
                        closure_minutes=480,
                        closed_berth_ids=(),
                        available_crane_count=4,
                    ),
                    strategy="multi_agent",
                    reference_preference_set_id=None,
                )
            )
        assert captured.value.details == {
            "field": "strategy",
            "supported_values": ["fcfs"],
        }
        assert (await service.list_runs()).total == 0
        await service.stop()
        await database.dispose()

    asyncio.run(exercise())
