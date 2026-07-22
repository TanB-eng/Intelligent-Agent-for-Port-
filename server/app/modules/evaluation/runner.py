import asyncio
from dataclasses import dataclass

from app.modules.consensus_selection import CoordinationOutcome
from app.modules.proposals_candidates import RatioCount
from app.modules.scenario_data import canonical_json_sha256

from .models import (
    EvaluationObservationArchive,
    EvaluationResult,
    SingleAgentResult,
    StrategyRunArchive,
    StrategyRunReference,
)
from .preference import PreferenceScorer
from .source import PreparedScenario


@dataclass(frozen=True)
class EvaluationExecution:
    runs: StrategyRunArchive
    observations: EvaluationObservationArchive


class EvaluationIntegrityError(RuntimeError):
    def __init__(self, reason: str, message: str, group_key=None) -> None:
        super().__init__(message)
        self.reason = reason
        self.group_key = group_key


class EvaluationRunner:
    def __init__(
        self,
        *,
        source_preparer,
        run_port,
        candidate_service,
        single_arm,
        multi_runner,
        fcfs_arm,
        repository=None,
        scorer: PreferenceScorer | None = None,
        concurrency: int = 2,
    ) -> None:
        if concurrency < 1 or concurrency > 2:
            raise ValueError("evaluation concurrency must be one or two")
        self._sources = source_preparer
        self._runs = run_port
        self._candidates = candidate_service
        self._single = single_arm
        self._multi = multi_runner
        self._fcfs = fcfs_arm
        self._repository = repository
        self._scorer = scorer or PreferenceScorer()
        self._concurrency = concurrency

    async def run(
        self,
        evaluation_id: str,
        scenario_ids: tuple[str, ...],
    ) -> EvaluationExecution:
        if len(scenario_ids) != 10 or len(set(scenario_ids)) != 10:
            raise ValueError("evaluation requires ten distinct scenarios")
        snapshots = {
            scenario_id: self._sources.freeze_scenario(scenario_id)
            for scenario_id in scenario_ids
        }
        semaphore = asyncio.Semaphore(self._concurrency)
        group_values = await asyncio.gather(
            *(
                self._run_group(
                    evaluation_id,
                    snapshots[scenario_id],
                    repeat_index,
                    semaphore,
                )
                for scenario_id in scenario_ids
                for repeat_index in range(3)
            )
        )
        groups_by_scenario = {scenario_id: [] for scenario_id in scenario_ids}
        observations = []
        for group, group_observations in group_values:
            groups_by_scenario[group.reference.scenario_id].append(group)
            observations.extend(group_observations)

        fcfs_values = await asyncio.gather(
            *(
                self._run_fcfs(
                    evaluation_id,
                    PreparedScenario(
                        snapshot=snapshots[scenario_id],
                        groups=tuple(
                            sorted(
                                groups_by_scenario[scenario_id],
                                key=lambda item: item.repeat_index,
                            )
                        ),
                    ),
                    semaphore,
                )
                for scenario_id in scenario_ids
            )
        )
        for values in fcfs_values:
            observations.extend(values)
        ordered_observations = tuple(
            sorted(
                observations,
                key=lambda item: (
                    item.scenario_id,
                    item.repeat_index,
                    {"fcfs": 0, "single_agent": 1, "multi_agent": 2}[item.strategy],
                ),
            )
        )
        validate_source_groups(ordered_observations)
        observation_archive = EvaluationObservationArchive(
            observations=ordered_observations
        )
        run_archive = _run_archive(ordered_observations)
        if self._repository is not None:
            await self._repository.save_results(ordered_observations)
        return EvaluationExecution(
            runs=run_archive,
            observations=observation_archive,
        )

    async def _run_group(
        self,
        evaluation_id,
        snapshot,
        repeat_index,
        semaphore,
    ):
        async with semaphore:
            group = await self._sources.prepare_group(
                evaluation_id,
                snapshot,
                repeat_index,
            )
            multi_execution = await self._multi.run_evaluation(
                group.multi_run_id,
                snapshot,
                group.reference,
                repeat_index,
            )
            await self._runs.complete(
                group.multi_run_id,
                multi_execution.result,
                multi_execution.selection_mode,
            )
            bundle = await self._multi.read_bundle(group.multi_run_id)
            multi_outcome = (
                CoordinationOutcome.model_validate(bundle["coordination_outcome"])
                if bundle and bundle.get("coordination_outcome") is not None
                else None
            )
            multi_observation = _observation(
                evaluation_id=evaluation_id,
                run_id=group.multi_run_id,
                scenario_id=snapshot.scenario_id,
                repeat_index=repeat_index,
                strategy="multi_agent",
                reference=group.reference,
                snapshot_hash=snapshot.snapshot_hash,
                result=multi_execution.result,
                coordination_outcome=multi_outcome,
            )

            source_workspace = await self._candidates.get_workspace(
                group.multi_run_id,
                1,
            )
            if source_workspace is None:
                raise ValueError("multi-agent run did not publish round-one workspace")
            await self._runs.mark_running(group.single_run_id)
            single_result = await self._single.run(
                snapshot,
                source_workspace,
                group.reference,
            )
            await self._runs.complete(
                group.single_run_id,
                single_result.selected_option.result,
                None,
            )
            single_observation = _observation(
                evaluation_id=evaluation_id,
                run_id=group.single_run_id,
                scenario_id=snapshot.scenario_id,
                repeat_index=repeat_index,
                strategy="single_agent",
                reference=group.reference,
                snapshot_hash=snapshot.snapshot_hash,
                result=single_result.selected_option.result,
                coordination_outcome=_single_outcome(
                    self._scorer,
                    snapshot,
                    group.reference,
                    single_result,
                ),
            )
            return group, (single_observation, multi_observation)

    async def _run_fcfs(self, evaluation_id, prepared, semaphore):
        async with semaphore:
            return await self._fcfs.execute(evaluation_id, prepared)


def _single_outcome(
    scorer: PreferenceScorer,
    snapshot,
    reference,
    value: SingleAgentResult,
) -> CoordinationOutcome:
    counts = scorer.score(
        snapshot,
        reference,
        value.selected_option.policy,
        value.selected_option.plan,
    )
    by_role = {
        role: (
            RatioCount(numerator=item.numerator, denominator=item.denominator)
            if item is not None
            else None
        )
        for role, item in counts.by_role.items()
    }
    minimum = (
        RatioCount(
            numerator=counts.minimum.numerator,
            denominator=counts.minimum.denominator,
        )
        if counts.minimum is not None
        else None
    )
    accepted = sum(item.accepted for item in value.role_evaluations)
    return CoordinationOutcome(
        stakeholder_acceptance_count=accepted,
        unanimous_consensus=accepted == 3,
        objecting_agent_count=3 - accepted,
        overridden_objection_count=0,
        forced_selection=True,
        applied_concession_count=0,
        role_preference_satisfaction=by_role,
        min_role_preference_satisfaction=minimum,
    )


def _observation(
    *,
    evaluation_id,
    run_id,
    scenario_id,
    repeat_index,
    strategy,
    reference,
    snapshot_hash,
    result,
    coordination_outcome,
) -> EvaluationResult:
    plan = result.plan
    feasible = result.feasible and plan is not None
    return EvaluationResult(
        evaluation_result_id=_stable_id(
            "result",
            evaluation_id,
            strategy,
            scenario_id,
            str(repeat_index),
        ),
        evaluation_id=evaluation_id,
        strategy_run_id=run_id,
        scenario_id=scenario_id,
        repeat_index=repeat_index,
        strategy=strategy,
        reference_preference_set_id=reference.reference_preference_set_id,
        preference_set_hash=reference.preference_set_hash,
        snapshot_hash=snapshot_hash,
        policy_hash=plan.policy_hash if feasible else None,
        plan_hash=plan.plan_hash if feasible else None,
        metrics_hash=result.metrics_hash if feasible else None,
        engine_version=plan.engine_version if feasible else "engine-v1",
        metrics_version=result.metrics_version,
        feasible=feasible,
        efficiency_metrics=result.efficiency_metrics if feasible else None,
        coordination_outcome=coordination_outcome,
        excluded=False,
        exclusion_reason=None,
    )


def _run_archive(
    observations: tuple[EvaluationResult, ...],
) -> StrategyRunArchive:
    by_id = {}
    for item in observations:
        by_id.setdefault(
            item.strategy_run_id,
            StrategyRunReference(
                strategy_run_id=item.strategy_run_id,
                scenario_id=item.scenario_id,
                repeat_index=0 if item.strategy == "fcfs" else item.repeat_index,
                strategy=item.strategy,
            ),
        )
    return StrategyRunArchive(
        runs=tuple(
            sorted(
                by_id.values(),
                key=lambda item: (
                    item.scenario_id,
                    item.strategy,
                    item.repeat_index,
                ),
            )
        )
    )


def validate_source_groups(observations: tuple[EvaluationResult, ...]) -> None:
    groups = {}
    for item in observations:
        groups.setdefault((item.scenario_id, item.repeat_index), []).append(item)
    for key, values in groups.items():
        if len(values) != 3 or {item.strategy for item in values} != {
            "fcfs",
            "single_agent",
            "multi_agent",
        }:
            raise EvaluationIntegrityError(
                "partial_failure",
                "source group requires exactly one observation per strategy",
                key,
            )
        if (
            len({item.reference_preference_set_id for item in values}) != 1
            or len({item.preference_set_hash for item in values}) != 1
            or len({item.snapshot_hash for item in values}) != 1
        ):
            raise EvaluationIntegrityError(
                "hash_mismatch",
                "source group hash mismatch",
                key,
            )
        if (
            len({item.engine_version for item in values}) != 1
            or len({item.metrics_version for item in values}) != 1
        ):
            raise EvaluationIntegrityError(
                "version_mismatch",
                "source group version mismatch",
                key,
            )


def _stable_id(prefix: str, *parts: str) -> str:
    return f"{prefix}-{canonical_json_sha256({'parts': parts})[:16]}"
