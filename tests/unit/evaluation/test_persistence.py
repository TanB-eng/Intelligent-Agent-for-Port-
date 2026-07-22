import asyncio
from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.modules.evaluation import (
    EvaluationReport,
    EvaluationResult,
    EvaluationRun,
    ExactRatio,
)
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter

from factories import HASH, option


NOW = datetime(2026, 7, 21, tzinfo=timezone.utc)


def evaluation_run() -> EvaluationRun:
    return EvaluationRun(
        evaluation_id="evaluation-1",
        status="completed",
        scenario_ids=tuple(f"scenario-{index}" for index in range(10)),
        fcfs_repeats=1,
        single_agent_repeats=3,
        multi_agent_repeats=3,
        model_name="evaluation-fake",
        actual_model_versions=("evaluation-fake-v1",),
        prompt_versions={"selection": "evaluation-fake-v1"},
        engine_version="engine-v1",
        metrics_version="metrics-v1",
        evaluation_config_hash=HASH,
        estimated_model_call_upper_bound=990,
        estimated_cost_upper_bound_cents=0,
        real_model_confirmed=False,
        started_at=NOW,
        completed_at=NOW,
    )


def observation(result_id: str = "result-1") -> EvaluationResult:
    return EvaluationResult(
        evaluation_result_id=result_id,
        evaluation_id="evaluation-1",
        strategy_run_id="strategy-run-1",
        scenario_id="scenario-0",
        repeat_index=0,
        strategy="single_agent",
        reference_preference_set_id="reference-1",
        preference_set_hash=HASH,
        snapshot_hash=HASH,
        policy_hash=HASH,
        plan_hash=HASH,
        metrics_hash=HASH,
        engine_version="engine-v1",
        metrics_version="metrics-v1",
        feasible=True,
        efficiency_metrics=option().result.efficiency_metrics,
        coordination_outcome=None,
        excluded=False,
        exclusion_reason=None,
    )


def report(run: EvaluationRun) -> EvaluationReport:
    return EvaluationReport(
        evaluation=run,
        metrics=(),
        feasibility_rates={
            strategy: ExactRatio(numerator=1, denominator=1)
            for strategy in ("fcfs", "single_agent", "multi_agent")
        },
        preference_set_hash_check_passed=True,
        coordination_hypothesis_met=False,
        efficiency_non_inferiority_met=True,
        allowed_claim="No coordination superiority claim.",
        model_call_count=0,
        elapsed_ms=0,
        estimated_cost_cents=0,
        audit_artifact_path="evaluation/evaluation-1.json",
    )


def test_evaluation_repository_owns_only_three_tables_and_round_trips_after_restart(
    tmp_path,
) -> None:
    from app.modules.evaluation.persistence import EvaluationRepository

    async def open_repository(path):
        database = Database(path)
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        repository = EvaluationRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        return database, writer, repository

    async def exercise() -> None:
        path = tmp_path / "app.db"
        database, writer, repository = await open_repository(path)
        async with database.engine.connect() as connection:
            run_columns_before = await connection.run_sync(
                lambda sync: inspect(sync).get_columns("runs")
            )

        run = evaluation_run()
        value = observation()
        published = report(run)
        await repository.create_run(run)
        await repository.save_results((value,))
        await repository.publish_report(published)

        async with database.engine.connect() as connection:
            tables = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
            run_columns_after = await connection.run_sync(
                lambda sync: inspect(sync).get_columns("runs")
            )
        assert {"evaluation_runs", "evaluation_results", "evaluation_reports"}.issubset(tables)
        assert [item["name"] for item in run_columns_before] == [
            item["name"] for item in run_columns_after
        ]

        await writer.stop()
        await database.dispose()

        database, writer, repository = await open_repository(path)
        assert await repository.get_run("evaluation-1") == run
        assert await repository.list_results("evaluation-1") == (value,)
        assert await repository.get_latest_report() == published
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_evaluation_result_unique_key_failure_rolls_back_whole_command(tmp_path) -> None:
    from app.modules.evaluation.persistence import EvaluationRepository

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        repository = EvaluationRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        await repository.create_run(evaluation_run())

        duplicate_key = observation("result-2").model_copy(
            update={"strategy_run_id": "strategy-run-2"}
        )
        with pytest.raises(IntegrityError):
            await repository.save_results((observation(), duplicate_key))
        assert await repository.list_results("evaluation-1") == ()

        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_evaluation_repository_updates_owned_batch_state_atomically(tmp_path) -> None:
    from app.modules.evaluation.persistence import EvaluationRepository

    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        repository = EvaluationRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        completed = evaluation_run()
        running = completed.model_copy(
            update={
                "status": "running",
                "actual_model_versions": (),
                "completed_at": None,
            }
        )
        await repository.create_run(running)

        await repository.update_run(completed)

        assert await repository.get_run(completed.evaluation_id) == completed
        with pytest.raises(ValueError, match="does not exist"):
            await repository.update_run(
                completed.model_copy(update={"evaluation_id": "evaluation-missing"})
            )
        assert await repository.get_run(completed.evaluation_id) == completed
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
