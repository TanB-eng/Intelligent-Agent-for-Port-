from itertools import product

from app.modules.deterministic_engine import (
    ResolvedPolicy,
    build_fcfs_policy,
    calculate_policy_hash,
    validate_policy,
)
from app.modules.scenario_data import ScenarioSnapshot

from .models import ReferencePreferenceSet


class CandidateEnumerationError(RuntimeError):
    pass


class CandidatePolicyEnumerator:
    def __init__(self) -> None:
        self.raw_combination_count = 0

    def enumerate(
        self,
        snapshot: ScenarioSnapshot,
        reference: ReferencePreferenceSet,
    ) -> tuple[ResolvedPolicy, ...]:
        base = build_fcfs_policy(snapshot)
        actions = [
            action
            for role in ("port", "carrier", "cargo_owner")
            for action in reference.proposals_by_role[role].actions
        ]
        vessels = {item.vessel_id: item for item in snapshot.vessels}

        vessel_orders = [base.vessel_priority_order]
        vessel_orders.extend(
            action.parameters.ordered_vessel_ids
            for action in actions
            if action.action_type == "set_vessel_priority"
        )
        requested_windows = {
            action.parameters.vessel_id: action.parameters
            for action in actions
            if action.action_type == "request_start_window"
        }
        vessel_orders.append(
            tuple(
                item.vessel_id
                for item in sorted(
                    snapshot.vessels,
                    key=lambda item: (
                        requested_windows.get(item.vessel_id).latest_minute
                        if item.vessel_id in requested_windows
                        else 10**9,
                        item.eta_minute,
                        item.vessel_id,
                    ),
                )
            )
        )
        deadlines = {
            vessel_id: min(
                (
                    batch.connection_deadline_minute
                    for batch in snapshot.cargo_batches
                    if batch.vessel_id == vessel_id
                    and batch.connection_deadline_minute is not None
                ),
                default=10**9,
            )
            for vessel_id in vessels
        }
        vessel_orders.append(
            tuple(sorted(vessels, key=lambda item: (deadlines[item], item)))
        )
        vessel_orders = _deduplicate(vessel_orders)[:4]

        berth_maps = [base.berth_preferences]
        proposed_berths = dict(base.berth_preferences)
        for action in actions:
            if action.action_type == "set_berth_preference":
                proposed_berths[action.parameters.vessel_id] = (
                    action.parameters.ordered_berth_ids
                )
        berth_maps.append(proposed_berths)
        berth_maps.append(
            {
                vessel_id: tuple(
                    sorted(
                        berth.berth_id
                        for berth in snapshot.berths
                        if not berth.compatible_vessel_ids
                        or vessel_id in berth.compatible_vessel_ids
                    )
                )
                for vessel_id in vessels
            }
        )
        berth_maps = _deduplicate(berth_maps)[:3]

        crane_maps = [base.requested_crane_counts]
        proposed_cranes = dict(base.requested_crane_counts)
        for action in actions:
            if action.action_type == "request_crane_count":
                proposed_cranes[action.parameters.vessel_id] = action.parameters.crane_count
        crane_maps.append(proposed_cranes)
        urgent_vessels = {
            batch.vessel_id
            for batch in snapshot.cargo_batches
            if batch.connection_deadline_minute is not None
        }
        crane_maps.append(
            {
                vessel_id: vessels[vessel_id].max_crane_count
                if vessel_id in urgent_vessels
                else 1
                for vessel_id in vessels
            }
        )
        crane_maps.append({vessel_id: 1 for vessel_id in vessels})
        crane_maps = _deduplicate(crane_maps)[:4]

        cargo_maps = [base.cargo_orders]
        proposed_cargo = dict(base.cargo_orders)
        for action in actions:
            if action.action_type == "set_cargo_order":
                proposed_cargo[action.parameters.vessel_id] = (
                    action.parameters.ordered_batch_ids
                )
        cargo_maps.append(proposed_cargo)
        cargo_maps.append(
            {
                vessel_id: tuple(
                    batch.cargo_batch_id
                    for batch in sorted(
                        (
                            item
                            for item in snapshot.cargo_batches
                            if item.vessel_id == vessel_id
                        ),
                        key=lambda item: (
                            item.connection_deadline_minute
                            if item.connection_deadline_minute is not None
                            else 10**9,
                            item.original_sequence,
                            item.cargo_batch_id,
                        ),
                    )
                )
                for vessel_id in vessels
            }
        )
        cargo_maps = _deduplicate(cargo_maps)[:3]

        self.raw_combination_count = (
            len(vessel_orders) * len(berth_maps) * len(crane_maps) * len(cargo_maps)
        )
        self._ensure_bound(self.raw_combination_count)

        source_action_ids = tuple(sorted(action.action_id for action in actions))
        policies: dict[str, ResolvedPolicy] = {}
        for vessel_order, berth_map, crane_map, cargo_map in product(
            vessel_orders, berth_maps, crane_maps, cargo_maps
        ):
            values = base.model_dump(mode="python")
            values.update(
                {
                    "vessel_priority_order": vessel_order,
                    "berth_preferences": berth_map,
                    "requested_crane_counts": crane_map,
                    "cargo_orders": cargo_map,
                    "source_action_ids": source_action_ids,
                    "policy_hash": "0" * 64,
                }
            )
            policy = ResolvedPolicy.model_validate(values)
            policy = policy.model_copy(
                update={"policy_hash": calculate_policy_hash(policy)}
            )
            validate_policy(snapshot, policy)
            policies.setdefault(policy.policy_hash, policy)
        return tuple(policies[key] for key in sorted(policies))

    def _ensure_bound(self, count: int) -> None:
        if count > 144:
            raise CandidateEnumerationError(
                f"raw candidate combinations exceed registered bound: {count}"
            )


def _deduplicate(values):
    unique = []
    seen = set()
    for value in values:
        marker = repr(value)
        if marker not in seen:
            seen.add(marker)
            unique.append(value)
    return unique
