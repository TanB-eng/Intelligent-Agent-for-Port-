from collections.abc import Iterable

from app.modules.scenario_data import (
    CargoBatch,
    ResourceCapacityInterval,
    ScenarioSnapshot,
)

from .errors import DeterministicEngineError, EngineInvariantError
from .hash_chain import calculate_plan_hash, calculate_plan_hash_from_values
from .models import (
    CargoCompletion,
    Infeasible,
    InfeasibleReason,
    RecoveryPlan,
    ResolvedPolicy,
    VesselAssignment,
)
from .policy import validate_policy
from .versions import ENGINE_VERSION


def _validation_error(reason: str) -> DeterministicEngineError:
    return DeterministicEngineError(
        "VALIDATION_ERROR",
        "recovery plan validation failed",
        {"reason": reason},
    )


def calculate_duration_minutes(
    workload_teu: int,
    crane_count: int,
    crane_rate_teu_per_hour: int,
) -> int:
    if workload_teu < 1 or crane_count < 1 or crane_rate_teu_per_hour < 1:
        raise _validation_error("duration inputs must be positive integers")
    denominator = crane_count * crane_rate_teu_per_hour
    raw_minutes = (60 * workload_teu + denominator - 1) // denominator
    return ((raw_minutes + 14) // 15) * 15


def _calendar_covers(
    calendar: tuple[ResourceCapacityInterval, ...],
    start_minute: int,
    end_minute: int,
    required_capacity: int,
) -> bool:
    cursor = start_minute
    for interval in calendar:
        if interval.end_minute <= cursor:
            continue
        if interval.start_minute > cursor:
            return False
        if interval.capacity < required_capacity:
            return False
        cursor = min(end_minute, interval.end_minute)
        if cursor == end_minute:
            return True
    return False


def _overlaps(
    first_start: int,
    first_end: int,
    second_start: int,
    second_end: int,
) -> bool:
    return first_start < second_end and second_start < first_end


def _capacity_at(
    calendar: tuple[ResourceCapacityInterval, ...],
    minute: int,
) -> int:
    for interval in calendar:
        if interval.start_minute <= minute < interval.end_minute:
            return interval.capacity
    return 0


def _crane_capacity_allows(
    calendar: tuple[ResourceCapacityInterval, ...],
    assignments: Iterable[VesselAssignment],
    start_minute: int,
    end_minute: int,
    crane_count: int,
) -> bool:
    existing = tuple(assignments)
    boundaries = {start_minute, end_minute}
    for interval in calendar:
        if start_minute < interval.start_minute < end_minute:
            boundaries.add(interval.start_minute)
        if start_minute < interval.end_minute < end_minute:
            boundaries.add(interval.end_minute)
    for assignment in existing:
        if _overlaps(
            start_minute,
            end_minute,
            assignment.start_minute,
            assignment.end_minute,
        ):
            boundaries.add(max(start_minute, assignment.start_minute))
            boundaries.add(min(end_minute, assignment.end_minute))

    ordered = sorted(boundaries)
    for left, right in zip(ordered, ordered[1:], strict=False):
        if left == right:
            continue
        used = sum(
            assignment.crane_count
            for assignment in existing
            if assignment.start_minute <= left < assignment.end_minute
        )
        if used + crane_count > _capacity_at(calendar, left):
            return False
    return True


def _cargo_completions(
    snapshot: ScenarioSnapshot,
    policy: ResolvedPolicy,
    assignment: VesselAssignment,
    cargo_by_id: dict[str, CargoBatch],
) -> tuple[CargoCompletion, ...]:
    cumulative_teu = 0
    completions: list[CargoCompletion] = []
    for sequence, cargo_batch_id in enumerate(
        policy.cargo_orders[assignment.vessel_id]
    ):
        batch = cargo_by_id[cargo_batch_id]
        cumulative_teu += batch.teu
        completion_minute = assignment.start_minute + calculate_duration_minutes(
            cumulative_teu,
            assignment.crane_count,
            snapshot.crane_rate_teu_per_hour,
        )
        deadline = batch.connection_deadline_minute
        completions.append(
            CargoCompletion(
                cargo_batch_id=cargo_batch_id,
                vessel_id=assignment.vessel_id,
                sequence=sequence,
                completion_minute=completion_minute,
                met_connection_deadline=(
                    None if deadline is None else completion_minute <= deadline
                ),
            )
        )
    return tuple(completions)


def _reason(
    code: str,
    entity_type: str,
    entity_id: str,
) -> InfeasibleReason:
    return InfeasibleReason(
        code=code,
        entity_type=entity_type,
        entity_id=entity_id,
    )


def _normalized_reasons(
    reasons: Iterable[InfeasibleReason],
) -> tuple[InfeasibleReason, ...]:
    values = tuple(reasons)
    if not values:
        return ()
    return Infeasible(reasons=values).reasons


def _compatible_berths(snapshot: ScenarioSnapshot, vessel_id: str):
    return tuple(
        berth
        for berth in snapshot.berths
        if not berth.compatible_vessel_ids
        or vessel_id in berth.compatible_vessel_ids
    )


def build_schedule(
    snapshot: ScenarioSnapshot,
    policy: ResolvedPolicy,
) -> RecoveryPlan | Infeasible:
    validate_policy(snapshot, policy)
    closure_minutes = snapshot.overrides.closure_minutes
    if closure_minutes is None:
        raise _validation_error("snapshot closure_minutes must be resolved")
    horizon_end = closure_minutes + 4320
    vessel_by_id = {vessel.vessel_id: vessel for vessel in snapshot.vessels}
    cargo_by_id = {
        batch.cargo_batch_id: batch for batch in snapshot.cargo_batches
    }
    protected_ids = set(policy.protected_cargo_batch_ids)
    assignments: list[VesselAssignment] = []
    cargo_completions: list[CargoCompletion] = []

    for vessel_id in policy.vessel_priority_order:
        vessel = vessel_by_id[vessel_id]
        crane_count = policy.requested_crane_counts[vessel_id]
        duration = calculate_duration_minutes(
            vessel.workload_teu,
            crane_count,
            snapshot.crane_rate_teu_per_hour,
        )
        compatible = _compatible_berths(snapshot, vessel_id)
        if not compatible:
            return Infeasible(
                reasons=(
                    _reason("no_compatible_berth", "vessel", vessel_id),
                )
            )

        berth_by_id = {berth.berth_id: berth for berth in compatible}
        preferences = policy.berth_preferences[vessel_id]
        ordered_berth_ids = tuple(preferences) + tuple(
            berth_id
            for berth_id in sorted(berth_by_id)
            if berth_id not in preferences
        )
        start_window = policy.start_windows[vessel_id]
        earliest_start = max(
            vessel.eta_minute,
            closure_minutes,
            start_window.earliest_minute,
        )
        if earliest_start > start_window.latest_minute:
            return Infeasible(
                reasons=(
                    _reason("start_window_unsatisfied", "vessel", vessel_id),
                )
            )
        latest_start = min(
            start_window.latest_minute,
            horizon_end - duration,
        )
        if latest_start < earliest_start:
            return Infeasible(
                reasons=(
                    _reason("planning_horizon_exceeded", "vessel", vessel_id),
                )
            )

        failed_reasons: list[InfeasibleReason] = []
        selected_assignment: VesselAssignment | None = None
        selected_completions: tuple[CargoCompletion, ...] = ()
        for start_minute in range(earliest_start, latest_start + 1):
            end_minute = start_minute + duration
            candidate = VesselAssignment(
                vessel_id=vessel_id,
                berth_id=ordered_berth_ids[0],
                start_minute=start_minute,
                end_minute=end_minute,
                crane_count=crane_count,
            )
            candidate_completions = _cargo_completions(
                snapshot,
                policy,
                candidate,
                cargo_by_id,
            )
            accepted_delay = policy.accepted_delay_minutes[vessel_id]
            if (
                accepted_delay is not None
                and max(0, end_minute - vessel.original_end_minute)
                > accepted_delay
            ):
                failed_reasons.append(
                    _reason("accepted_delay_exceeded", "vessel", vessel_id)
                )
                continue

            missed_protected = tuple(
                completion
                for completion in candidate_completions
                if completion.cargo_batch_id in protected_ids
                and completion.met_connection_deadline is False
            )
            if missed_protected:
                failed_reasons.extend(
                    _reason(
                        "protected_cargo_deadline_missed",
                        "cargo_batch",
                        completion.cargo_batch_id,
                    )
                    for completion in missed_protected
                )
                continue

            for berth_id in ordered_berth_ids:
                berth = berth_by_id[berth_id]
                if not _calendar_covers(
                    berth.availability,
                    start_minute,
                    end_minute,
                    1,
                ):
                    failed_reasons.append(
                        _reason("berth_unavailable", "berth", berth_id)
                    )
                    continue
                if any(
                    assignment.berth_id == berth_id
                    and _overlaps(
                        start_minute,
                        end_minute,
                        assignment.start_minute,
                        assignment.end_minute,
                    )
                    for assignment in assignments
                ):
                    failed_reasons.append(
                        _reason("berth_overlap", "berth", berth_id)
                    )
                    continue
                if not _crane_capacity_allows(
                    snapshot.crane_capacity_calendar,
                    assignments,
                    start_minute,
                    end_minute,
                    crane_count,
                ):
                    failed_reasons.append(
                        _reason("crane_capacity_exceeded", "vessel", vessel_id)
                    )
                    continue
                selected_assignment = candidate.model_copy(
                    update={"berth_id": berth_id}
                )
                selected_completions = candidate_completions
                break
            if selected_assignment is not None:
                break

        if selected_assignment is None:
            if not failed_reasons:
                failed_reasons.append(
                    _reason("berth_unavailable", "vessel", vessel_id)
                )
            return Infeasible(reasons=tuple(failed_reasons))
        assignments.append(selected_assignment)
        cargo_completions.extend(selected_completions)

    values = {
        "assignments": tuple(
            sorted(assignments, key=lambda assignment: assignment.vessel_id)
        ),
        "cargo_completions": tuple(
            sorted(
                cargo_completions,
                key=lambda completion: (
                    completion.vessel_id,
                    completion.sequence,
                ),
            )
        ),
        "snapshot_hash": snapshot.snapshot_hash,
        "policy_hash": policy.policy_hash,
        "engine_version": ENGINE_VERSION,
    }
    plan = RecoveryPlan(
        **values,
        plan_hash=calculate_plan_hash_from_values(values),
    )
    violations = validate_plan(snapshot, policy, plan)
    if violations:
        raise EngineInvariantError(
            f"generated recovery plan violates constraints: {violations!r}"
        )
    return plan


def validate_plan(
    snapshot: ScenarioSnapshot,
    policy: ResolvedPolicy,
    plan: RecoveryPlan,
) -> tuple[InfeasibleReason, ...]:
    validate_policy(snapshot, policy)
    if plan.snapshot_hash != snapshot.snapshot_hash:
        raise _validation_error("plan snapshot_hash mismatch")
    if plan.policy_hash != policy.policy_hash:
        raise _validation_error("plan policy_hash mismatch")
    if plan.engine_version != ENGINE_VERSION:
        raise _validation_error("plan engine_version mismatch")
    if plan.plan_hash != calculate_plan_hash(plan):
        raise _validation_error("plan_hash mismatch")

    closure_minutes = snapshot.overrides.closure_minutes
    if closure_minutes is None:
        raise _validation_error("snapshot closure_minutes must be resolved")
    horizon_end = closure_minutes + 4320
    vessel_by_id = {vessel.vessel_id: vessel for vessel in snapshot.vessels}
    berth_by_id = {berth.berth_id: berth for berth in snapshot.berths}
    cargo_by_id = {
        batch.cargo_batch_id: batch for batch in snapshot.cargo_batches
    }
    assignments_by_vessel: dict[str, list[VesselAssignment]] = {
        vessel_id: [] for vessel_id in vessel_by_id
    }
    completions_by_cargo: dict[str, list[CargoCompletion]] = {
        cargo_id: [] for cargo_id in cargo_by_id
    }
    reasons: list[InfeasibleReason] = []

    for assignment in plan.assignments:
        if assignment.vessel_id not in assignments_by_vessel:
            reasons.append(
                _reason("duration_rule_violated", "scenario", snapshot.scenario_id)
            )
            continue
        assignments_by_vessel[assignment.vessel_id].append(assignment)
    for vessel_id, vessel_assignments in assignments_by_vessel.items():
        if len(vessel_assignments) != 1:
            reasons.append(
                _reason("duration_rule_violated", "vessel", vessel_id)
            )

    for completion in plan.cargo_completions:
        if completion.cargo_batch_id not in completions_by_cargo:
            reasons.append(
                _reason(
                    "cargo_completion_rule_violated",
                    "scenario",
                    snapshot.scenario_id,
                )
            )
            continue
        completions_by_cargo[completion.cargo_batch_id].append(completion)
    for cargo_id, cargo_completions in completions_by_cargo.items():
        if len(cargo_completions) != 1:
            reasons.append(
                _reason("cargo_completion_rule_violated", "cargo_batch", cargo_id)
            )

    for assignment in plan.assignments:
        vessel = vessel_by_id.get(assignment.vessel_id)
        if vessel is None:
            continue
        berth = berth_by_id.get(assignment.berth_id)
        if berth is None or (
            berth.compatible_vessel_ids
            and assignment.vessel_id not in berth.compatible_vessel_ids
        ):
            reasons.append(
                _reason("no_compatible_berth", "vessel", assignment.vessel_id)
            )
        elif not _calendar_covers(
            berth.availability,
            assignment.start_minute,
            assignment.end_minute,
            1,
        ):
            reasons.append(
                _reason("berth_unavailable", "berth", berth.berth_id)
            )

        if assignment.start_minute < vessel.eta_minute:
            reasons.append(
                _reason("assignment_before_eta", "vessel", assignment.vessel_id)
            )
        if assignment.start_minute < closure_minutes:
            reasons.append(
                _reason(
                    "assignment_before_reopen", "vessel", assignment.vessel_id
                )
            )
        if assignment.end_minute > horizon_end:
            reasons.append(
                _reason(
                    "planning_horizon_exceeded", "vessel", assignment.vessel_id
                )
            )

        expected_duration = calculate_duration_minutes(
            vessel.workload_teu,
            policy.requested_crane_counts[assignment.vessel_id],
            snapshot.crane_rate_teu_per_hour,
        )
        if (
            assignment.crane_count
            != policy.requested_crane_counts[assignment.vessel_id]
            or assignment.end_minute - assignment.start_minute
            != expected_duration
        ):
            reasons.append(
                _reason("duration_rule_violated", "vessel", assignment.vessel_id)
            )

        window = policy.start_windows[assignment.vessel_id]
        if not (
            window.earliest_minute
            <= assignment.start_minute
            <= window.latest_minute
        ):
            reasons.append(
                _reason(
                    "start_window_unsatisfied", "vessel", assignment.vessel_id
                )
            )
        accepted_delay = policy.accepted_delay_minutes[assignment.vessel_id]
        if (
            accepted_delay is not None
            and max(0, assignment.end_minute - vessel.original_end_minute)
            > accepted_delay
        ):
            reasons.append(
                _reason(
                    "accepted_delay_exceeded", "vessel", assignment.vessel_id
                )
            )

        expected_completions = _cargo_completions(
            snapshot,
            policy,
            assignment,
            cargo_by_id,
        )
        expected_by_id = {
            completion.cargo_batch_id: completion
            for completion in expected_completions
        }
        for cargo_batch_id in policy.cargo_orders[assignment.vessel_id]:
            actual_values = completions_by_cargo[cargo_batch_id]
            if len(actual_values) != 1:
                continue
            actual = actual_values[0]
            expected = expected_by_id[cargo_batch_id]
            if actual != expected:
                reasons.append(
                    _reason(
                        "cargo_completion_rule_violated",
                        "cargo_batch",
                        cargo_batch_id,
                    )
                )
            if (
                cargo_batch_id in policy.protected_cargo_batch_ids
                and actual.completion_minute
                > cargo_by_id[cargo_batch_id].connection_deadline_minute
            ):
                reasons.append(
                    _reason(
                        "protected_cargo_deadline_missed",
                        "cargo_batch",
                        cargo_batch_id,
                    )
                )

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
                entity_id = (
                    first.berth_id
                    if first.berth_id in berth_by_id
                    else snapshot.scenario_id
                )
                entity_type = (
                    "berth" if first.berth_id in berth_by_id else "scenario"
                )
                reasons.append(_reason("berth_overlap", entity_type, entity_id))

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
        active = tuple(
            assignment
            for assignment in plan.assignments
            if assignment.start_minute <= left < assignment.end_minute
        )
        if sum(item.crane_count for item in active) > _capacity_at(
            snapshot.crane_capacity_calendar,
            left,
        ):
            for assignment in active:
                entity_id = (
                    assignment.vessel_id
                    if assignment.vessel_id in vessel_by_id
                    else snapshot.scenario_id
                )
                entity_type = (
                    "vessel"
                    if assignment.vessel_id in vessel_by_id
                    else "scenario"
                )
                reasons.append(
                    _reason("crane_capacity_exceeded", entity_type, entity_id)
                )

    return _normalized_reasons(reasons)
