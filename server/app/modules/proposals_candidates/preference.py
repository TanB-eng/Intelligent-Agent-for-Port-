from app.modules.deterministic_engine import RecoveryPlan, ResolvedPolicy
from app.modules.scenario_data import ScenarioSnapshot

from .models import RatioCount, ReferencePreferenceSet, RolePreferenceCounts


class PreferenceScorer:
    def score(
        self,
        snapshot: ScenarioSnapshot,
        policy: ResolvedPolicy,
        plan: RecoveryPlan,
        reference: ReferencePreferenceSet,
    ) -> RolePreferenceCounts:
        assignments = {item.vessel_id: item for item in plan.assignments}
        completions = {
            item.cargo_batch_id: item for item in plan.cargo_completions
        }
        vessels = {item.vessel_id: item for item in snapshot.vessels}
        values: RolePreferenceCounts = {}
        for role in ("port", "carrier", "cargo_owner"):
            actions = reference.proposals_by_role[role].actions
            satisfied = 0
            for action in actions:
                parameters = action.parameters
                if action.action_type == "set_vessel_priority":
                    matched = (
                        policy.vessel_priority_order
                        == parameters.ordered_vessel_ids
                    )
                elif action.action_type == "set_berth_preference":
                    matched = (
                        policy.berth_preferences[parameters.vessel_id]
                        == parameters.ordered_berth_ids
                    )
                elif action.action_type == "request_crane_count":
                    matched = (
                        policy.requested_crane_counts[parameters.vessel_id]
                        == parameters.crane_count
                    )
                elif action.action_type == "set_cargo_order":
                    matched = (
                        policy.cargo_orders[parameters.vessel_id]
                        == parameters.ordered_batch_ids
                    )
                elif action.action_type == "request_start_window":
                    assignment = assignments[parameters.vessel_id]
                    matched = (
                        parameters.earliest_minute
                        <= assignment.start_minute
                        <= parameters.latest_minute
                    )
                elif action.action_type == "accept_delay":
                    assignment = assignments[parameters.vessel_id]
                    delay = max(
                        0,
                        assignment.end_minute
                        - vessels[parameters.vessel_id].original_end_minute,
                    )
                    matched = delay <= parameters.max_delay_minutes
                elif action.action_type == "protect_cargo_batch":
                    completion = completions[parameters.cargo_batch_id]
                    matched = completion.met_connection_deadline is True
                else:
                    raise AssertionError("closed proposal action union exhausted")
                satisfied += int(matched)
            values[role] = (
                RatioCount(numerator=satisfied, denominator=len(actions))
                if actions
                else None
            )
        return values


def compare_ratios(left: RatioCount, right: RatioCount) -> int:
    left_value = left.numerator * right.denominator
    right_value = right.numerator * left.denominator
    return (left_value > right_value) - (left_value < right_value)
