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


def test_strategy_provider_priority_is_order_independent_and_ties_fail(
    tmp_path: Path,
) -> None:
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    class Provider:
        async def __call__(self, run_id, snapshot):
            raise AssertionError("not executed by this registration test")

        async def read_bundle(self, run_id):
            return None

    database = Database(tmp_path / "app.db")
    service = RunService(
        ScenarioService(SCENARIOS), database, DatabaseWriter(database)
    )
    low = Provider()
    high = Provider()
    service.register_strategy_executor(
        "multi_agent", high, high, priority=6, owner_module="module-06"
    )
    service.register_strategy_executor(
        "multi_agent", low, low, priority=5, owner_module="module-05"
    )
    assert service._strategy_executors["multi_agent"] is high
    assert service._coordination_readers["multi_agent"] is high

    with pytest.raises(ValueError, match="priority"):
        service.register_strategy_executor(
            "multi_agent", Provider(), Provider(), priority=6, owner_module="duplicate"
        )
    asyncio.run(database.dispose())


def test_run_detail_composes_registered_module_result_bundle(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.models import CreateRunRequest, StrategyExecutionResult
    from app.modules.run_api_frontend.persistence import Database
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter
    from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate

    class Provider:
        def __init__(self) -> None:
            self.bundle = None

        async def __call__(self, run_id, snapshot):
            policy = build_fcfs_policy(snapshot)
            result = simulate(snapshot, build_schedule(snapshot, policy))
            self.bundle = {
                "selected_option": None,
                "negotiation_responses": (),
                "coordination_outcome": None,
                "decision_trace": None,
                "concessions": ({"concession_id": "concession-2"}, {"concession_id": "concession-1"}),
                "concession_batch_result": {"applied": True},
                "two_round_coordination_result": {"status": "selected"},
            }
            return StrategyExecutionResult(
                result=result,
                selection_mode="deterministic_fallback",
            )

        async def read_bundle(self, run_id):
            return self.bundle

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        service = RunService(
            ScenarioService(SCENARIOS), database, DatabaseWriter(database)
        )
        provider = Provider()
        service.register_strategy_executor(
            "multi_agent", provider, provider, priority=6, owner_module="module-06"
        )
        await service.start()
        created = await service.create_run(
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
        detail = await service.wait_for_terminal(created.run_id)
        assert tuple(item["concession_id"] for item in detail.concessions) == (
            "concession-1",
            "concession-2",
        )
        assert detail.concession_batch_result == {"applied": True}
        assert detail.two_round_coordination_result == {"status": "selected"}
        await service.stop()
        await database.dispose()

    asyncio.run(exercise())
