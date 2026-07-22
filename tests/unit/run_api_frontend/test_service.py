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
                "reliability_stage": "round_1_complete",
                "last_completed_event_seq": 7,
                "elapsed_run_ms": 1200,
                "elapsed_model_ms": 900,
                "model_call_count": 3,
                "extra_transport_retry_count": 1,
                "soft_budget_triggered": False,
                "hard_budget_triggered": False,
                "degradation_reason": None,
                "replay_available": True,
                "graph_version": "reliability-1",
                "model_calls": ({"purpose": "proposal_port"},),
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
        assert detail.reliability_stage == "round_1_complete"
        assert detail.last_completed_event_seq == 7
        assert detail.elapsed_run_ms == 1200
        assert detail.extra_transport_retry_count == 1
        assert detail.replay_available is True
        assert detail.graph_version == "reliability-1"
        assert detail.model_calls == ({"purpose": "proposal_port"},)
        await service.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_service_pauses_interrupted_run_and_queues_valid_resume(tmp_path: Path) -> None:
    from app.modules.run_api_frontend.errors import RunValidationError
    from app.modules.run_api_frontend.persistence import Database, RunRow
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        service = RunService(
            ScenarioService(SCENARIOS), database, DatabaseWriter(database)
        )
        await database.initialize()
        await service.writer.start()
        await service.writer.create_run(
            run_id="run-resume",
            scenario_id="competition-main",
            strategy="multi_agent",
            snapshot_json=ScenarioService(SCENARIOS).get_scenario(
                "competition-main"
            ).model_dump(mode="json"),
            snapshot_hash="a" * 64,
            created_at="2026-07-20T00:00:00Z",
        )
        await service.events.append(
            "run-resume", "freeze_snapshot", "snapshot_frozen", "已冻结", {}
        )
        with pytest.raises(RunValidationError):
            await service.pause_interrupted(
                "run-resume",
                stage="collect_proposals",
                expected_last_event_seq=0,
                reason="process_restarted",
            )
        assert (await service.get_run("run-resume")).status == "queued"
        await service.pause_interrupted(
            "run-resume",
            stage="collect_proposals",
            expected_last_event_seq=1,
            reason="process_restarted",
        )
        paused = await service.get_run("run-resume")
        assert paused.status == "paused"
        assert paused.stage == "collect_proposals"
        assert paused.pause_reason == "process_restarted"
        assert paused.degraded is True
        async with database.sessions() as session:
            assert (await session.get(RunRow, "run-resume")).active_slot == 1
        with pytest.raises(RunValidationError):
            await service.pause_interrupted(
                "run-resume",
                stage="collect_proposals",
                expected_last_event_seq=1,
                reason="process_restarted",
            )
        with pytest.raises(RunValidationError):
            await service.queue_resume("run-resume", expected_last_event_seq=0)

        async with database.sessions() as session:
            async with session.begin():
                (await session.get(RunRow, "run-resume")).active_slot = None
        with pytest.raises(RunValidationError):
            await service.queue_resume("run-resume", expected_last_event_seq=1)
        async with database.sessions() as session:
            async with session.begin():
                (await session.get(RunRow, "run-resume")).active_slot = 1

        enqueued: list[str] = []

        async def record_enqueue(run_id: str) -> None:
            enqueued.append(run_id)

        service.worker.enqueue = record_enqueue
        await service.queue_resume("run-resume", expected_last_event_seq=1)
        queued = await service.get_run("run-resume")
        assert queued.status == "queued"
        assert queued.stage == "collect_proposals"
        assert queued.pause_reason is None
        assert enqueued == ["run-resume"]
        assert (await service.list_runs(limit=10, offset=0)).total == 1
        assert await service.events.current_seq("run-resume") == 1
        with pytest.raises(RunValidationError):
            await service.queue_resume("run-resume", expected_last_event_seq=1)
        assert enqueued == ["run-resume"]

        await service.writer.set_running("run-resume", "2026-07-20T00:00:01Z")
        await service.pause_interrupted(
            "run-resume",
            stage="round_1_complete",
            expected_last_event_seq=1,
            reason="process_restarted",
        )
        running_paused = await service.get_run("run-resume")
        assert running_paused.status == "paused"
        assert running_paused.stage == "round_1_complete"
        assert await service.events.current_seq("run-resume") == 1
        await service.writer.finish_run(
            "run-resume", status="failed", feasible=None, failure_json={}
        )
        with pytest.raises(RunValidationError):
            await service.pause_interrupted(
                "run-resume",
                stage="round_1_complete",
                expected_last_event_seq=1,
                reason="process_restarted",
            )
        await service.writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_local_evaluation_port_owns_lifecycle_without_worker_or_active_slot(tmp_path: Path) -> None:
    from app.core.contracts import ApiErrorBody
    from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
    from app.modules.run_api_frontend.persistence import Database, RunRow
    from app.modules.run_api_frontend.service import RunService
    from app.modules.run_api_frontend.writer import DatabaseWriter

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        service = RunService(ScenarioService(SCENARIOS), database, DatabaseWriter(database))
        await service.start()
        snapshot = service.scenarios.freeze_snapshot(
            "competition-main",
            ScenarioOverrides(closure_minutes=480, closed_berth_ids=(), available_crane_count=4),
        )
        enqueued: list[str] = []

        async def record_enqueue(run_id: str) -> None:
            enqueued.append(run_id)

        service.worker.enqueue = record_enqueue
        created = await service.evaluation.create(
            run_id="eval-fcfs",
            strategy="fcfs",
            snapshot=snapshot,
        )
        await service.evaluation.mark_running(created.run_id)
        result = simulate(snapshot, build_schedule(snapshot, build_fcfs_policy(snapshot)))
        await service.evaluation.complete(created.run_id, result, "fcfs")
        detail = await service.get_run(created.run_id)
        assert detail.status == "completed" and detail.result == result
        assert enqueued == []
        async with database.sessions() as session:
            assert (await session.get(RunRow, created.run_id)).active_slot is None

        failed = await service.evaluation.create(
            run_id="eval-failed",
            strategy="single_agent",
            snapshot=snapshot,
            reference_preference_set_id="reference-1",
        )
        await service.evaluation.mark_running(failed.run_id)
        await service.evaluation.fail(
            failed.run_id,
            ApiErrorBody(code="INTERNAL_ERROR", message="evaluation failed", details=None, trace_id="trace-1"),
        )
        assert (await service.get_run(failed.run_id)).status == "failed"
        await service.stop()
        await database.dispose()

    asyncio.run(exercise())
