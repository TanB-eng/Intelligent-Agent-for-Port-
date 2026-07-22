from app.modules.consensus_selection import CoordinationOutcome
from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.proposals_candidates import RatioCount
from app.modules.scenario_data import canonical_json_sha256

from .models import EvaluationResult
from .preference import PreferenceScorer
from .source import PreparedScenario


class FcfsArm:
    def __init__(self, run_port, scorer: PreferenceScorer | None = None) -> None:
        self._runs = run_port
        self._scorer = scorer or PreferenceScorer()

    async def execute(
        self,
        evaluation_id: str,
        prepared: PreparedScenario,
    ) -> tuple[EvaluationResult, ...]:
        snapshot = prepared.snapshot
        run_id = _stable_id(
            "run-fcfs",
            evaluation_id,
            snapshot.scenario_id,
        )
        await self._runs.create(
            run_id=run_id,
            strategy="fcfs",
            snapshot=snapshot,
            reference_preference_set_id=None,
        )
        await self._runs.mark_running(run_id)
        policy = build_fcfs_policy(snapshot)
        plan = build_schedule(snapshot, policy)
        result = simulate(snapshot, plan)
        await self._runs.complete(run_id, result, None)

        observations = []
        for group in prepared.groups:
            coordination = None
            if result.feasible and result.plan is not None:
                counts = self._scorer.score(
                    snapshot,
                    group.reference,
                    policy,
                    result.plan,
                )
                coordination = _coordination_outcome(counts)
            observations.append(
                EvaluationResult(
                    evaluation_result_id=_stable_id(
                        "result-fcfs",
                        evaluation_id,
                        snapshot.scenario_id,
                        str(group.repeat_index),
                    ),
                    evaluation_id=evaluation_id,
                    strategy_run_id=run_id,
                    scenario_id=snapshot.scenario_id,
                    repeat_index=group.repeat_index,
                    strategy="fcfs",
                    reference_preference_set_id=(
                        group.reference.reference_preference_set_id
                    ),
                    preference_set_hash=group.reference.preference_set_hash,
                    snapshot_hash=snapshot.snapshot_hash,
                    policy_hash=policy.policy_hash if result.feasible else None,
                    plan_hash=(
                        result.plan.plan_hash
                        if result.feasible and result.plan is not None
                        else None
                    ),
                    metrics_hash=result.metrics_hash if result.feasible else None,
                    engine_version=policy.engine_version,
                    metrics_version=result.metrics_version,
                    feasible=result.feasible,
                    efficiency_metrics=result.efficiency_metrics,
                    coordination_outcome=coordination,
                    excluded=False,
                    exclusion_reason=None,
                )
            )
        return tuple(observations)


def _coordination_outcome(counts) -> CoordinationOutcome:
    by_role = {
        role: (
            RatioCount(
                numerator=value.numerator,
                denominator=value.denominator,
            )
            if value is not None
            else None
        )
        for role, value in counts.by_role.items()
    }
    minimum = (
        RatioCount(
            numerator=counts.minimum.numerator,
            denominator=counts.minimum.denominator,
        )
        if counts.minimum is not None
        else None
    )
    accepted = sum(
        value is not None and value.numerator == value.denominator
        for value in by_role.values()
    )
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


def _stable_id(prefix: str, *parts: str) -> str:
    digest = canonical_json_sha256({"parts": parts})
    return f"{prefix}-{digest[:16]}"
