from app.modules.deterministic_engine import RecoveryPlan, ResolvedPolicy
from app.modules.proposals_candidates import ReferencePreferenceSet
from app.modules.scenario_data import ScenarioSnapshot

from .models import ExactRatio, StrictPreferenceCounts


def minimum_ratio(values: tuple[ExactRatio, ...]) -> ExactRatio | None:
    if not values:
        return None
    result = values[0]
    for value in values[1:]:
        if value.numerator * result.denominator < result.numerator * value.denominator:
            result = value
    return result


class PreferenceScorer:
    def score(
        self,
        snapshot: ScenarioSnapshot,
        reference: ReferencePreferenceSet,
        policy: ResolvedPolicy,
        plan: RecoveryPlan,
        *,
        conceded_action_ids: tuple[str, ...] = (),
        fallback_covered_action_ids: tuple[str, ...] = (),
    ) -> StrictPreferenceCounts:
        conceded = set(conceded_action_ids)
        covered = set(fallback_covered_action_ids)
        assignments = {item.vessel_id: item for item in plan.assignments}
        completions = {item.cargo_batch_id: item for item in plan.cargo_completions}
        vessels = {item.vessel_id: item for item in snapshot.vessels}
        by_role = {}
        for role in ("port", "carrier", "cargo_owner"):
            actions = reference.proposals_by_role[role].actions
            if not actions:
                by_role[role] = None
                continue
            retained = 0
            for value in actions:
                if value.action_id in conceded or value.action_id in covered:
                    continue
                parameters = value.parameters
                if value.action_type == "set_vessel_priority":
                    matched = (
                        policy.vessel_priority_order
                        == parameters.ordered_vessel_ids
                    )
                elif value.action_type == "set_berth_preference":
                    matched = (
                        policy.berth_preferences.get(parameters.vessel_id)
                        == parameters.ordered_berth_ids
                    )
                elif value.action_type == "request_crane_count":
                    matched = (
                        policy.requested_crane_counts.get(parameters.vessel_id)
                        == parameters.crane_count
                    )
                elif value.action_type == "set_cargo_order":
                    matched = (
                        policy.cargo_orders.get(parameters.vessel_id)
                        == parameters.ordered_batch_ids
                    )
                elif value.action_type == "request_start_window":
                    assignment = assignments.get(parameters.vessel_id)
                    matched = (
                        assignment is not None
                        and parameters.earliest_minute
                        <= assignment.start_minute
                        <= parameters.latest_minute
                    )
                elif value.action_type == "accept_delay":
                    assignment = assignments.get(parameters.vessel_id)
                    vessel = vessels.get(parameters.vessel_id)
                    matched = (
                        assignment is not None
                        and vessel is not None
                        and max(0, assignment.end_minute - vessel.original_end_minute)
                        <= parameters.max_delay_minutes
                    )
                else:
                    completion = completions.get(parameters.cargo_batch_id)
                    matched = completion is not None and completion.met_connection_deadline is True
                retained += int(matched)
            by_role[role] = ExactRatio(numerator=retained, denominator=len(actions))
        available = tuple(value for value in by_role.values() if value is not None)
        return StrictPreferenceCounts(
            by_role=by_role,
            minimum=minimum_ratio(available),
            applied_concession_count=len(conceded),
            fallback_covered_count=len(covered),
        )
