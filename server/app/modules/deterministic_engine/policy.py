from app.modules.scenario_data import ScenarioSnapshot

from .errors import DeterministicEngineError
from .hash_chain import calculate_policy_hash, calculate_policy_hash_from_values
from .models import PolicyStartWindow, ResolvedPolicy
from .versions import ENGINE_VERSION, POLICY_SCHEMA_VERSION


def _validation_error(reason: str) -> DeterministicEngineError:
    return DeterministicEngineError(
        "VALIDATION_ERROR",
        "resolved policy validation failed",
        {"reason": reason},
    )


def _require_exact_keys(
    field_name: str,
    values: dict[str, object],
    expected_ids: set[str],
) -> None:
    if set(values) != expected_ids:
        raise _validation_error(f"{field_name} must cover every vessel exactly")


def validate_policy(
    snapshot: ScenarioSnapshot,
    policy: ResolvedPolicy,
) -> None:
    vessel_by_id = {vessel.vessel_id: vessel for vessel in snapshot.vessels}
    berth_by_id = {berth.berth_id: berth for berth in snapshot.berths}
    cargo_by_id = {
        batch.cargo_batch_id: batch for batch in snapshot.cargo_batches
    }
    vessel_ids = set(vessel_by_id)

    if policy.policy_schema_version != POLICY_SCHEMA_VERSION:
        raise _validation_error("policy_schema_version mismatch")
    if policy.engine_version != ENGINE_VERSION:
        raise _validation_error("engine_version mismatch")
    if policy.snapshot_hash != snapshot.snapshot_hash:
        raise _validation_error("snapshot_hash mismatch")

    priority_ids = policy.vessel_priority_order
    if len(priority_ids) != len(set(priority_ids)) or set(priority_ids) != vessel_ids:
        raise _validation_error(
            "vessel_priority_order must contain every vessel exactly once"
        )

    for field_name, values in (
        ("berth_preferences", policy.berth_preferences),
        ("requested_crane_counts", policy.requested_crane_counts),
        ("start_windows", policy.start_windows),
        ("accepted_delay_minutes", policy.accepted_delay_minutes),
        ("cargo_orders", policy.cargo_orders),
    ):
        _require_exact_keys(field_name, values, vessel_ids)

    for vessel_id, preferences in policy.berth_preferences.items():
        if len(preferences) != len(set(preferences)):
            raise _validation_error("berth preference IDs must be unique")
        for berth_id in preferences:
            berth = berth_by_id.get(berth_id)
            if berth is None:
                raise _validation_error("berth preference references unknown berth")
            if (
                berth.compatible_vessel_ids
                and vessel_id not in berth.compatible_vessel_ids
            ):
                raise _validation_error("berth preference is incompatible")

    for vessel_id, crane_count in policy.requested_crane_counts.items():
        if crane_count > vessel_by_id[vessel_id].max_crane_count:
            raise _validation_error("requested crane count exceeds vessel maximum")

    cargo_ids_by_vessel: dict[str, set[str]] = {
        vessel_id: set() for vessel_id in vessel_ids
    }
    for batch in snapshot.cargo_batches:
        cargo_ids_by_vessel[batch.vessel_id].add(batch.cargo_batch_id)

    for vessel_id, cargo_order in policy.cargo_orders.items():
        if len(cargo_order) != len(set(cargo_order)):
            raise _validation_error("cargo order IDs must be unique")
        if set(cargo_order) != cargo_ids_by_vessel[vessel_id]:
            raise _validation_error(
                "cargo order must contain every vessel batch exactly once"
            )

    if policy.protected_cargo_batch_ids != tuple(
        sorted(set(policy.protected_cargo_batch_ids))
    ):
        raise _validation_error("protected cargo IDs must be sorted and unique")
    for cargo_batch_id in policy.protected_cargo_batch_ids:
        batch = cargo_by_id.get(cargo_batch_id)
        if batch is None:
            raise _validation_error("protected cargo references unknown batch")
        if batch.connection_deadline_minute is None:
            raise _validation_error("protected cargo must have a deadline")

    if policy.source_action_ids != tuple(sorted(set(policy.source_action_ids))):
        raise _validation_error("source action IDs must be sorted and unique")

    if policy.policy_hash != calculate_policy_hash(policy):
        raise _validation_error("policy_hash mismatch")


def build_fcfs_policy(snapshot: ScenarioSnapshot) -> ResolvedPolicy:
    closure_minutes = snapshot.overrides.closure_minutes
    if closure_minutes is None:
        raise _validation_error("snapshot closure_minutes must be resolved")

    ordered_vessels = sorted(
        snapshot.vessels,
        key=lambda vessel: (vessel.eta_minute, vessel.vessel_id),
    )
    cargo_by_vessel = {
        vessel.vessel_id: [] for vessel in snapshot.vessels
    }
    for batch in snapshot.cargo_batches:
        cargo_by_vessel[batch.vessel_id].append(batch)

    values = {
        "policy_schema_version": POLICY_SCHEMA_VERSION,
        "vessel_priority_order": tuple(
            vessel.vessel_id for vessel in ordered_vessels
        ),
        "berth_preferences": {
            vessel.vessel_id: () for vessel in snapshot.vessels
        },
        "requested_crane_counts": {
            vessel.vessel_id: min(2, vessel.max_crane_count)
            for vessel in snapshot.vessels
        },
        "start_windows": {
            vessel.vessel_id: PolicyStartWindow(
                earliest_minute=vessel.eta_minute,
                latest_minute=closure_minutes + 4320,
            )
            for vessel in snapshot.vessels
        },
        "accepted_delay_minutes": {
            vessel.vessel_id: None for vessel in snapshot.vessels
        },
        "protected_cargo_batch_ids": (),
        "cargo_orders": {
            vessel.vessel_id: tuple(
                batch.cargo_batch_id
                for batch in sorted(
                    cargo_by_vessel[vessel.vessel_id],
                    key=lambda batch: batch.original_sequence,
                )
            )
            for vessel in snapshot.vessels
        },
        "source_action_ids": (),
        "snapshot_hash": snapshot.snapshot_hash,
        "engine_version": ENGINE_VERSION,
    }
    policy = ResolvedPolicy(
        **values,
        policy_hash=calculate_policy_hash_from_values(values),
    )
    validate_policy(snapshot, policy)
    return policy
