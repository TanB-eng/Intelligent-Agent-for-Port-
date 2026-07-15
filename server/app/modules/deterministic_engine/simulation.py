from app.modules.scenario_data import ScenarioSnapshot

from .errors import EngineInvariantError
from .hash_chain import calculate_metrics_hash, calculate_plan_hash
from .models import (
    EfficiencyMetrics,
    Infeasible,
    RecoveryPlan,
    SimulationResult,
)
from .scheduler import (
    _calendar_covers,
    _capacity_at,
    _overlaps,
    calculate_duration_minutes,
)
from .versions import ENGINE_VERSION, METRICS_VERSION


def _plan_invariant_violations(
    snapshot: ScenarioSnapshot,
    plan: RecoveryPlan,
) -> tuple[str, ...]:
    violations: list[str] = []
    closure_minutes = snapshot.overrides.closure_minutes
    if closure_minutes is None:
        return ("snapshot closure_minutes is unresolved",)
    horizon_end = closure_minutes + 4320
    vessel_by_id = {vessel.vessel_id: vessel for vessel in snapshot.vessels}
    berth_by_id = {berth.berth_id: berth for berth in snapshot.berths}
    cargo_by_id = {
        batch.cargo_batch_id: batch for batch in snapshot.cargo_batches
    }

    if plan.snapshot_hash != snapshot.snapshot_hash:
        violations.append("snapshot_hash mismatch")
    if plan.engine_version != ENGINE_VERSION:
        violations.append("engine_version mismatch")
    if plan.plan_hash != calculate_plan_hash(plan):
        violations.append("plan_hash mismatch")

    assignments_by_vessel: dict[str, list] = {
        vessel_id: [] for vessel_id in vessel_by_id
    }
    for assignment in plan.assignments:
        if assignment.vessel_id not in assignments_by_vessel:
            violations.append("unknown assignment vessel")
            continue
        assignments_by_vessel[assignment.vessel_id].append(assignment)
    if any(len(values) != 1 for values in assignments_by_vessel.values()):
        violations.append("assignment coverage mismatch")

    completions_by_cargo: dict[str, list] = {
        cargo_id: [] for cargo_id in cargo_by_id
    }
    for completion in plan.cargo_completions:
        if completion.cargo_batch_id not in completions_by_cargo:
            violations.append("unknown cargo completion")
            continue
        completions_by_cargo[completion.cargo_batch_id].append(completion)
    if any(len(values) != 1 for values in completions_by_cargo.values()):
        violations.append("cargo completion coverage mismatch")

    for assignment in plan.assignments:
        vessel = vessel_by_id.get(assignment.vessel_id)
        if vessel is None:
            continue
        berth = berth_by_id.get(assignment.berth_id)
        if berth is None:
            violations.append("unknown assignment berth")
        elif (
            berth.compatible_vessel_ids
            and assignment.vessel_id not in berth.compatible_vessel_ids
        ):
            violations.append("incompatible assignment berth")
        elif not _calendar_covers(
            berth.availability,
            assignment.start_minute,
            assignment.end_minute,
            1,
        ):
            violations.append("berth calendar violation")

        if assignment.start_minute < vessel.eta_minute:
            violations.append("assignment before ETA")
        if assignment.start_minute < closure_minutes:
            violations.append("assignment before reopening")
        if assignment.end_minute > horizon_end:
            violations.append("planning horizon exceeded")
        if assignment.crane_count > vessel.max_crane_count:
            violations.append("vessel crane maximum exceeded")
        expected_duration = calculate_duration_minutes(
            vessel.workload_teu,
            assignment.crane_count,
            snapshot.crane_rate_teu_per_hour,
        )
        if assignment.end_minute - assignment.start_minute != expected_duration:
            violations.append("duration rule violated")

    for index, first in enumerate(plan.assignments):
        for second in plan.assignments[index + 1 :]:
            if (
                first.berth_id == second.berth_id
                and _overlaps(
                    first.start_minute,
                    first.end_minute,
                    second.start_minute,
                    second.end_minute,
                )
            ):
                violations.append("berth overlap")

    boundaries = {
        boundary
        for assignment in plan.assignments
        for boundary in (assignment.start_minute, assignment.end_minute)
    }
    boundaries.update(
        boundary
        for interval in snapshot.crane_capacity_calendar
        for boundary in (interval.start_minute, interval.end_minute)
    )
    ordered_boundaries = sorted(boundaries)
    for left, right in zip(
        ordered_boundaries,
        ordered_boundaries[1:],
        strict=False,
    ):
        if left == right:
            continue
        used = sum(
            assignment.crane_count
            for assignment in plan.assignments
            if assignment.start_minute <= left < assignment.end_minute
        )
        if used > _capacity_at(snapshot.crane_capacity_calendar, left):
            violations.append("crane capacity exceeded")

    for vessel_id, assignment_values in assignments_by_vessel.items():
        if len(assignment_values) != 1:
            continue
        assignment = assignment_values[0]
        actual_completions = sorted(
            (
                values[0]
                for cargo_id, values in completions_by_cargo.items()
                if len(values) == 1
                and cargo_by_id[cargo_id].vessel_id == vessel_id
            ),
            key=lambda completion: completion.sequence,
        )
        expected_cargo_ids = {
            batch.cargo_batch_id
            for batch in snapshot.cargo_batches
            if batch.vessel_id == vessel_id
        }
        if (
            {item.cargo_batch_id for item in actual_completions}
            != expected_cargo_ids
            or [item.sequence for item in actual_completions]
            != list(range(len(actual_completions)))
        ):
            violations.append("cargo sequence coverage mismatch")
            continue
        cumulative_teu = 0
        for completion in actual_completions:
            batch = cargo_by_id[completion.cargo_batch_id]
            cumulative_teu += batch.teu
            expected_minute = (
                assignment.start_minute
                + calculate_duration_minutes(
                    cumulative_teu,
                    assignment.crane_count,
                    snapshot.crane_rate_teu_per_hour,
                )
            )
            deadline = batch.connection_deadline_minute
            expected_deadline_result = (
                None if deadline is None else expected_minute <= deadline
            )
            if (
                completion.vessel_id != vessel_id
                or completion.completion_minute != expected_minute
                or completion.met_connection_deadline
                != expected_deadline_result
            ):
                violations.append("cargo completion rule violated")

    return tuple(sorted(set(violations)))


def calculate_efficiency_metrics(
    snapshot: ScenarioSnapshot,
    plan: RecoveryPlan,
) -> EfficiencyMetrics:
    vessel_by_id = {vessel.vessel_id: vessel for vessel in snapshot.vessels}
    cargo_by_id = {
        batch.cargo_batch_id: batch for batch in snapshot.cargo_batches
    }
    completion_by_id = {
        completion.cargo_batch_id: completion
        for completion in plan.cargo_completions
    }
    delays = tuple(
        max(
            0,
            assignment.end_minute
            - vessel_by_id[assignment.vessel_id].original_end_minute,
        )
        for assignment in plan.assignments
    )
    urgent_batches = tuple(
        batch
        for batch in snapshot.cargo_batches
        if batch.connection_deadline_minute is not None
    )
    urgent_total_teu = sum(batch.teu for batch in urgent_batches)
    urgent_ontime_teu = sum(
        batch.teu
        for batch in urgent_batches
        if completion_by_id[batch.cargo_batch_id].completion_minute
        <= batch.connection_deadline_minute
    )
    changed_berth_count = sum(
        assignment.berth_id
        != vessel_by_id[assignment.vessel_id].original_berth_id
        for assignment in plan.assignments
    )
    total_delay = sum(delays)
    urgent_missed_teu = urgent_total_teu - urgent_ontime_teu
    costs = snapshot.cost_parameters
    closure_minutes = snapshot.overrides.closure_minutes
    if closure_minutes is None:
        raise EngineInvariantError("snapshot closure_minutes is unresolved")
    recovery_minutes = (
        max(
            (assignment.end_minute for assignment in plan.assignments),
            default=closure_minutes,
        )
        - closure_minutes
    )
    return EfficiencyMetrics(
        urgent_ontime_teu=urgent_ontime_teu,
        urgent_total_teu=urgent_total_teu,
        urgent_missed_teu=urgent_missed_teu,
        total_vessel_delay_minutes=total_delay,
        max_vessel_delay_minutes=max(delays, default=0),
        recovery_minutes=recovery_minutes,
        simulated_loss_cents=(
            total_delay * costs.delay_cost_cents_per_minute
            + urgent_missed_teu * costs.miss_penalty_cents_per_teu
            + changed_berth_count * costs.berth_change_cost_cents
        ),
        changed_berth_count=changed_berth_count,
    )


def simulate(
    snapshot: ScenarioSnapshot,
    schedule: RecoveryPlan | Infeasible,
) -> SimulationResult:
    if isinstance(schedule, Infeasible):
        return SimulationResult(
            feasible=False,
            plan=None,
            infeasible_reasons=schedule.reasons,
            efficiency_metrics=None,
            metrics_version=METRICS_VERSION,
            metrics_hash=None,
        )

    violations = _plan_invariant_violations(snapshot, schedule)
    if violations:
        raise EngineInvariantError(
            f"purported recovery plan violates invariants: {violations!r}"
        )
    metrics = calculate_efficiency_metrics(snapshot, schedule)
    metrics_hash = calculate_metrics_hash(
        metrics,
        schedule.plan_hash,
        METRICS_VERSION,
    )
    return SimulationResult(
        feasible=True,
        plan=schedule,
        infeasible_reasons=(),
        efficiency_metrics=metrics,
        metrics_version=METRICS_VERSION,
        metrics_hash=metrics_hash,
    )
