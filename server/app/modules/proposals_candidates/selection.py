from collections import defaultdict

from .models import CandidateEvaluation, RatioCount
from .preference import compare_ratios


METRICS = (
    "urgent_missed_teu",
    "total_vessel_delay_minutes",
    "max_vessel_delay_minutes",
    "recovery_minutes",
    "simulated_loss_cents",
)


def mark_pareto(
    evaluations: tuple[CandidateEvaluation, ...],
) -> tuple[CandidateEvaluation, ...]:
    feasible = [item for item in evaluations if item.result.feasible]
    marked = []
    for item in evaluations:
        dominated = not item.result.feasible or any(
            other.candidate_id != item.candidate_id and _dominates(other, item)
            for other in feasible
        )
        marked.append(item.model_copy(update={"pareto_dominated": dominated}))
    return tuple(sorted(marked, key=lambda item: item.candidate_id))


def protected_truncate(
    evaluations: tuple[CandidateEvaluation, ...], max_candidates: int = 6
) -> tuple[CandidateEvaluation, ...]:
    candidates = tuple(
        sorted(
            (
                item
                for item in evaluations
                if item.result.feasible and not item.pareto_dominated
            ),
            key=lambda item: item.candidate_id,
        )
    )
    if not candidates:
        return ()
    rank_sums = _rank_sums(candidates)
    slots: list[tuple[str, CandidateEvaluation]] = []
    for role in ("port", "carrier", "cargo_owner"):
        slots.append((f"{role}_best", _best_ratio(candidates, role)))
    slots.extend(
        (
            ("balance_best", _best_balance(candidates)),
            (
                "loss_best",
                min(
                    candidates,
                    key=lambda item: (
                        item.result.efficiency_metrics.simulated_loss_cents,
                        item.policy.policy_hash,
                    ),
                ),
            ),
            (
                "rank_sum_best",
                min(
                    candidates,
                    key=lambda item: (
                        rank_sums[item.candidate_id], item.policy.policy_hash
                    ),
                ),
            ),
        )
    )
    codes: dict[str, set[str]] = defaultdict(set)
    selected: set[str] = set()
    for code, item in slots:
        codes[item.candidate_id].add(code)
        selected.add(item.candidate_id)

    for item in sorted(
        candidates,
        key=lambda value: (rank_sums[value.candidate_id], value.policy.policy_hash),
    ):
        if len(selected) >= max_candidates:
            break
        selected.add(item.candidate_id)

    retained = [
        item.model_copy(
            update={"retained_slot_codes": tuple(sorted(codes[item.candidate_id]))}
        )
        for item in candidates
        if item.candidate_id in selected
    ]
    return tuple(sorted(retained, key=lambda item: item.candidate_id))


def _dominates(left: CandidateEvaluation, right: CandidateEvaluation) -> bool:
    left_metrics = left.result.efficiency_metrics
    right_metrics = right.result.efficiency_metrics
    if left_metrics is None or right_metrics is None:
        return False
    comparisons = [
        getattr(left_metrics, name) <= getattr(right_metrics, name)
        for name in METRICS
    ]
    strict = [
        getattr(left_metrics, name) < getattr(right_metrics, name)
        for name in METRICS
    ]
    return all(comparisons) and any(strict)


def _best_ratio(
    candidates: tuple[CandidateEvaluation, ...], role: str
) -> CandidateEvaluation:
    best = candidates[0]
    for item in candidates[1:]:
        comparison = _compare_optional(
            item.role_preference_counts[role],
            best.role_preference_counts[role],
        )
        if comparison > 0 or (
            comparison == 0 and item.policy.policy_hash < best.policy.policy_hash
        ):
            best = item
    return best


def _best_balance(
    candidates: tuple[CandidateEvaluation, ...],
) -> CandidateEvaluation:
    best = candidates[0]
    for item in candidates[1:]:
        comparison = _compare_optional(_minimum_ratio(item), _minimum_ratio(best))
        if comparison > 0 or (
            comparison == 0 and item.policy.policy_hash < best.policy.policy_hash
        ):
            best = item
    return best


def _minimum_ratio(item: CandidateEvaluation) -> RatioCount | None:
    values = [value for value in item.role_preference_counts.values() if value]
    if not values:
        return None
    minimum = values[0]
    for value in values[1:]:
        if compare_ratios(value, minimum) < 0:
            minimum = value
    return minimum


def _compare_optional(left: RatioCount | None, right: RatioCount | None) -> int:
    if left is None:
        return 0 if right is None else -1
    if right is None:
        return 1
    return compare_ratios(left, right)


def _rank_sums(candidates: tuple[CandidateEvaluation, ...]) -> dict[str, int]:
    sums = {item.candidate_id: 0 for item in candidates}
    for metric in METRICS:
        ordered = sorted(
            candidates,
            key=lambda item: (
                getattr(item.result.efficiency_metrics, metric),
                item.policy.policy_hash,
            ),
        )
        for rank, item in enumerate(ordered, start=1):
            sums[item.candidate_id] += rank
    return sums
