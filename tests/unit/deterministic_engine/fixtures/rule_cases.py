from dataclasses import dataclass
from typing import Callable

from app.modules.deterministic_engine import (
    ExpectedHashes,
    Infeasible,
    PolicyStartWindow,
    RecoveryPlan,
    ResolvedPolicy,
    build_fcfs_policy,
    build_schedule,
    calculate_policy_hash,
    simulate,
)
from app.modules.scenario_data import Berth, ResourceCapacityInterval, ScenarioSnapshot

from factories import cargo, snapshot, vessel


Schedule = RecoveryPlan | Infeasible


def _berth(
    berth_id: str,
    *,
    start_minute: int = 480,
    end_minute: int = 4800,
) -> Berth:
    return Berth(
        berth_id=berth_id,
        name=berth_id,
        compatible_vessel_ids=(),
        availability=(
            ResourceCapacityInterval(
                start_minute=0,
                end_minute=start_minute,
                capacity=0,
            ),
            ResourceCapacityInterval(
                start_minute=start_minute,
                end_minute=end_minute,
                capacity=1,
            ),
        ),
    )


def _rehash_policy(policy: ResolvedPolicy, **updates: object) -> ResolvedPolicy:
    candidate = policy.model_copy(update=updates)
    return candidate.model_copy(
        update={"policy_hash": calculate_policy_hash(candidate)}
    )


@dataclass(frozen=True)
class RuleCase:
    name: str
    snapshot: ScenarioSnapshot
    policy: ResolvedPolicy
    expected_type: type[RecoveryPlan] | type[Infeasible]
    check: Callable[[Schedule], bool]

    def assert_outcome(self, schedule: Schedule) -> None:
        assert self.check(schedule), self.name


def _neutral_case() -> RuleCase:
    frozen = snapshot()
    return RuleCase(
        name="no-conflict-neutral-policy",
        snapshot=frozen,
        policy=build_fcfs_policy(frozen),
        expected_type=RecoveryPlan,
        check=lambda schedule: isinstance(schedule, RecoveryPlan)
        and schedule.assignments[0].start_minute == 480,
    )


def _binding_conflict_case() -> RuleCase:
    frozen = snapshot()
    policy = _rehash_policy(
        build_fcfs_policy(frozen),
        start_windows={
            "vessel-1": PolicyStartWindow(
                earliest_minute=510,
                latest_minute=510,
            )
        },
    )
    return RuleCase(
        name="binding-window-conflict",
        snapshot=frozen,
        policy=policy,
        expected_type=RecoveryPlan,
        check=lambda schedule: isinstance(schedule, RecoveryPlan)
        and schedule.assignments[0].start_minute == 510,
    )


def _scarcity_case() -> RuleCase:
    frozen = snapshot(
        vessels=(
            vessel("vessel-a", original_end_minute=480),
            vessel("vessel-b", original_end_minute=480),
        ),
        cargo_batches=(
            cargo("cargo-a", vessel_id="vessel-a"),
            cargo("cargo-b", vessel_id="vessel-b"),
        ),
    )
    return RuleCase(
        name="feasible-scarcity",
        snapshot=frozen,
        policy=build_fcfs_policy(frozen),
        expected_type=RecoveryPlan,
        check=lambda schedule: isinstance(schedule, RecoveryPlan)
        and [item.start_minute for item in schedule.assignments] == [480, 495],
    )


def _infeasible_case() -> RuleCase:
    frozen = snapshot(crane_capacity=1)
    return RuleCase(
        name="hard-infeasibility",
        snapshot=frozen,
        policy=build_fcfs_policy(frozen),
        expected_type=Infeasible,
        check=lambda schedule: isinstance(schedule, Infeasible)
        and {reason.code for reason in schedule.reasons}
        == {"crane_capacity_exceeded"},
    )


def _capacity_boundary_case() -> RuleCase:
    frozen = snapshot(
        crane_calendar=(
            ResourceCapacityInterval(
                start_minute=0,
                end_minute=480,
                capacity=0,
            ),
            ResourceCapacityInterval(
                start_minute=480,
                end_minute=495,
                capacity=2,
            ),
            ResourceCapacityInterval(
                start_minute=495,
                end_minute=4800,
                capacity=1,
            ),
        ),
    )
    return RuleCase(
        name="capacity-half-open-boundary",
        snapshot=frozen,
        policy=build_fcfs_policy(frozen),
        expected_type=RecoveryPlan,
        check=lambda schedule: isinstance(schedule, RecoveryPlan)
        and schedule.assignments[0].end_minute == 495,
    )


def _calendar_boundary_case() -> RuleCase:
    frozen = snapshot(berths=(_berth("berth-1", start_minute=503),))
    return RuleCase(
        name="compiled-calendar-boundary",
        snapshot=frozen,
        policy=build_fcfs_policy(frozen),
        expected_type=RecoveryPlan,
        check=lambda schedule: isinstance(schedule, RecoveryPlan)
        and schedule.assignments[0].start_minute == 503,
    )


def _tie_break_case() -> RuleCase:
    frozen = snapshot(berths=(_berth("berth-b"), _berth("berth-a")))
    return RuleCase(
        name="berth-id-tie-break",
        snapshot=frozen,
        policy=build_fcfs_policy(frozen),
        expected_type=RecoveryPlan,
        check=lambda schedule: isinstance(schedule, RecoveryPlan)
        and schedule.assignments[0].berth_id == "berth-a",
    )


RULE_CASES = (
    _binding_conflict_case(),
    _neutral_case(),
    _scarcity_case(),
    _infeasible_case(),
    _capacity_boundary_case(),
    _calendar_boundary_case(),
    _tie_break_case(),
)


def tampered_replay_case() -> tuple[
    ScenarioSnapshot,
    ResolvedPolicy,
    ExpectedHashes,
]:
    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    schedule = build_schedule(frozen, policy)
    assert isinstance(schedule, RecoveryPlan)
    result = simulate(frozen, schedule)
    assert result.metrics_hash is not None
    return frozen, policy, ExpectedHashes(
        policy_hash=policy.policy_hash,
        plan_hash="f" * 64,
        metrics_hash=result.metrics_hash,
    )
