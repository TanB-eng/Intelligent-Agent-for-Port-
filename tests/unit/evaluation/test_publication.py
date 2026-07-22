import asyncio
from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.evaluation import (
    EvaluationObservationArchive,
    EvaluationReport,
    EvaluationResult,
    EvaluationRun,
    ExactRatio,
    StrategyRunArchive,
    StrategyRunReference,
)
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter

from factories import HASH, option


NOW = datetime(2026, 7, 21, tzinfo=timezone.utc)


def publication_values():
    run = EvaluationRun(
        evaluation_id="evaluation-1",
        status="completed",
        scenario_ids=tuple(f"scenario-{index}" for index in range(10)),
        fcfs_repeats=1,
        single_agent_repeats=3,
        multi_agent_repeats=3,
        model_name="evaluation-fake",
        actual_model_versions=("evaluation-fake-v1",),
        prompt_versions={"selection": "v1"},
        engine_version="engine-1",
        metrics_version="metrics-1",
        evaluation_config_hash=HASH,
        estimated_model_call_upper_bound=990,
        estimated_cost_upper_bound_cents=0,
        real_model_confirmed=False,
        started_at=NOW,
        completed_at=NOW,
    )
    metrics = option().result.efficiency_metrics
    observations = []
    run_refs = []
    for scenario in range(10):
        scenario_id = f"scenario-{scenario}"
        fcfs_run_id = f"fcfs-{scenario}"
        run_refs.append(
            StrategyRunReference(
                strategy_run_id=fcfs_run_id,
                scenario_id=scenario_id,
                repeat_index=0,
                strategy="fcfs",
            )
        )
        for repeat in range(3):
            reference_id = f"reference-{scenario}-{repeat}"
            for strategy in ("fcfs", "single_agent", "multi_agent"):
                strategy_run_id = (
                    fcfs_run_id
                    if strategy == "fcfs"
                    else f"{strategy}-{scenario}-{repeat}"
                )
                if strategy != "fcfs":
                    run_refs.append(
                        StrategyRunReference(
                            strategy_run_id=strategy_run_id,
                            scenario_id=scenario_id,
                            repeat_index=repeat,
                            strategy=strategy,
                        )
                    )
                observations.append(
                    EvaluationResult(
                        evaluation_result_id=f"result-{strategy}-{scenario}-{repeat}",
                        evaluation_id=run.evaluation_id,
                        strategy_run_id=strategy_run_id,
                        scenario_id=scenario_id,
                        repeat_index=repeat,
                        strategy=strategy,
                        reference_preference_set_id=reference_id,
                        preference_set_hash=HASH,
                        snapshot_hash=HASH,
                        policy_hash=HASH,
                        plan_hash=HASH,
                        metrics_hash=HASH,
                        engine_version="engine-1",
                        metrics_version="metrics-1",
                        feasible=True,
                        efficiency_metrics=metrics,
                        coordination_outcome=None,
                        excluded=False,
                        exclusion_reason=None,
                    )
                )
    report = EvaluationReport(
        evaluation=run,
        metrics=(),
        feasibility_rates={
            strategy: ExactRatio(numerator=1, denominator=1)
            for strategy in ("fcfs", "single_agent", "multi_agent")
        },
        preference_set_hash_check_passed=True,
        coordination_hypothesis_met=False,
        efficiency_non_inferiority_met=True,
        allowed_claim="No multi-agent coordination superiority claim is allowed.",
        model_call_count=0,
        elapsed_ms=0,
        estimated_cost_cents=0,
        audit_artifact_path="evaluation/evaluation-1.json",
    )
    return (
        run,
        StrategyRunArchive(runs=tuple(run_refs)),
        EvaluationObservationArchive(observations=tuple(observations)),
        report,
    )


def test_completed_report_publication_is_traceable_and_immutable(tmp_path) -> None:
    from app.modules.evaluation.persistence import EvaluationRepository

    async def exercise():
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        repository = EvaluationRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        run, runs, observations, report = publication_values()
        await repository.create_run(run)
        await repository.save_results(observations.observations)
        await repository.publish_completed_report(report, runs, observations)
        assert await repository.get_latest_report() == report
        with pytest.raises(IntegrityError):
            await repository.publish_completed_report(report, runs, observations)
        assert await repository.get_latest_report() == report
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_mixed_source_publication_fails_without_latest_report(tmp_path) -> None:
    from app.modules.evaluation.persistence import EvaluationRepository

    async def exercise():
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        repository = EvaluationRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        run, runs, observations, report = publication_values()
        mixed = list(observations.observations)
        mixed[-1] = mixed[-1].model_copy(update={"preference_set_hash": "b" * 64})
        mixed_archive = EvaluationObservationArchive(observations=tuple(mixed))
        await repository.create_run(run)
        await repository.save_results(mixed_archive.observations)
        with pytest.raises(Exception, match="hash mismatch"):
            await repository.publish_completed_report(report, runs, mixed_archive)
        assert await repository.get_latest_report() is None
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())


def test_mixed_actual_model_versions_cannot_publish(tmp_path) -> None:
    from app.modules.evaluation.persistence import EvaluationRepository

    async def exercise():
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        repository = EvaluationRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        run, runs, observations, report = publication_values()
        mixed_run = run.model_copy(
            update={"actual_model_versions": ("evaluation-fake-v1", "evaluation-fake-v2")}
        )
        mixed_report = report.model_copy(update={"evaluation": mixed_run})
        await repository.create_run(mixed_run)
        await repository.save_results(observations.observations)
        with pytest.raises(ValueError, match="one actual model version"):
            await repository.publish_completed_report(mixed_report, runs, observations)
        assert await repository.get_latest_report() is None
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
