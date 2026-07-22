from app.modules.deterministic_engine import (
    CargoCompletion,
    EfficiencyMetrics,
    PolicyStartWindow,
    RecoveryPlan,
    ResolvedPolicy,
    SimulationResult,
    VesselAssignment,
)
from app.modules.proposals_candidates import (
    AgentProposal,
    CandidateComparisonItem,
    CandidateSet,
    ProposalCandidateWorkspace,
    RatioCount,
    ReferencePreferenceSet,
    ResolutionOption,
)
from app.modules.scenario_data import (
    Berth,
    CargoBatch,
    CostParameters,
    ResourceCapacityInterval,
    ScenarioOverrides,
    ScenarioSnapshot,
    Vessel,
)


HASH = "a" * 64


def snapshot(*, original_end_minute: int = 25) -> ScenarioSnapshot:
    return ScenarioSnapshot(
        scenario_id="scenario-1",
        scenario_version="1.0.0",
        snapshot_schema_version="1.2",
        scenario_start_at="2026-07-21T00:00:00Z",
        planning_horizon_minutes=4320,
        overrides=ScenarioOverrides(
            closure_minutes=0,
            closed_berth_ids=(),
            available_crane_count=4,
        ),
        berths=(
            Berth(
                berth_id="b1",
                name="Berth 1",
                compatible_vessel_ids=("v1",),
                availability=(ResourceCapacityInterval(start_minute=0, end_minute=4320, capacity=1),),
            ),
        ),
        crane_capacity_calendar=(ResourceCapacityInterval(start_minute=0, end_minute=4320, capacity=4),),
        vessels=(
            Vessel(
                vessel_id="v1",
                name="Vessel 1",
                eta_minute=0,
                workload_teu=2,
                max_crane_count=2,
                original_berth_id="b1",
                original_start_minute=10,
                original_end_minute=original_end_minute,
                original_crane_count=2,
                desired_recovery_window={"start_minute": 10, "end_minute": 30},
                desired_crane_count=2,
            ),
        ),
        cargo_batches=(
            CargoBatch(cargo_batch_id="c1", vessel_id="v1", teu=1, criticality="emergency", connection_deadline_minute=30, original_sequence=0),
            CargoBatch(cargo_batch_id="c2", vessel_id="v1", teu=1, criticality="normal", connection_deadline_minute=None, original_sequence=1),
        ),
        crane_rate_teu_per_hour=20,
        cost_parameters=CostParameters(
            delay_cost_cents_per_minute=100,
            miss_penalty_cents_per_teu=10000,
            berth_change_cost_cents=50000,
        ),
        snapshot_hash=HASH,
    )


def action(action_id: str, action_type: str, parameters: dict) -> dict:
    targets = tuple(str(value) for value in parameters.values() if isinstance(value, str)) or ("v1",)
    return {
        "action_id": action_id,
        "action_type": action_type,
        "target_entity_ids": targets,
        "source_refs": ("fixture",),
        "rationale": "golden fixture",
        "parameters": parameters,
    }


def reference(actions_by_role: dict[str, list[dict]]) -> ReferencePreferenceSet:
    proposals = {}
    for role in ("port", "carrier", "cargo_owner"):
        values = actions_by_role.get(role) or [
            action(f"noop-{role}", "request_crane_count", {"vessel_id": "v1", "crane_count": 2})
        ]
        proposals[role] = AgentProposal(
            proposal_id=f"proposal-{role}",
            run_id="run-source",
            agent_role=role,
            actions=values,
            snapshot_hash=HASH,
            prompt_version="proposal-v1",
            model_version="fake-v1",
        )
    return ReferencePreferenceSet(
        reference_preference_set_id="reference-1",
        scenario_id="scenario-1",
        repeat_index=0,
        proposals_by_role=proposals,
        preference_set_hash=HASH,
    )


def policy(**updates) -> ResolvedPolicy:
    values = {
        "policy_schema_version": "1.0",
        "vessel_priority_order": ("v1", "v2"),
        "berth_preferences": {"v1": ("b1", "b2"), "v2": ("b2",)},
        "requested_crane_counts": {"v1": 2, "v2": 1},
        "start_windows": {"v1": PolicyStartWindow(earliest_minute=10, latest_minute=20), "v2": PolicyStartWindow(earliest_minute=0, latest_minute=30)},
        "accepted_delay_minutes": {"v1": 5, "v2": None},
        "protected_cargo_batch_ids": ("c1",),
        "cargo_orders": {"v1": ("c1", "c2"), "v2": ()},
        "source_action_ids": (),
        "snapshot_hash": HASH,
        "engine_version": "engine-v1",
        "policy_hash": HASH,
    }
    values.update(updates)
    return ResolvedPolicy(**values)


def plan(*, start_minute: int = 20, met_deadline: bool | None = True) -> RecoveryPlan:
    return RecoveryPlan(
        assignments=(VesselAssignment(vessel_id="v1", berth_id="b1", start_minute=start_minute, end_minute=start_minute + 10, crane_count=2),),
        cargo_completions=(CargoCompletion(cargo_batch_id="c1", vessel_id="v1", sequence=0, completion_minute=start_minute + 5, met_connection_deadline=met_deadline),),
        snapshot_hash=HASH,
        policy_hash=HASH,
        engine_version="engine-v1",
        plan_hash=HASH,
    )


def option(option_id: str = "option-1") -> ResolutionOption:
    selected_policy = policy()
    selected_plan = plan()
    result = SimulationResult(
        feasible=True,
        plan=selected_plan,
        infeasible_reasons=(),
        efficiency_metrics=EfficiencyMetrics(
            urgent_ontime_teu=1,
            urgent_total_teu=1,
            urgent_missed_teu=0,
            total_vessel_delay_minutes=5,
            max_vessel_delay_minutes=5,
            recovery_minutes=30,
            simulated_loss_cents=100,
            changed_berth_count=0,
        ),
        metrics_version="metrics-v1",
        metrics_hash=HASH,
    )
    return ResolutionOption(
        option_id=option_id,
        candidate_set_id="candidate-set-1",
        policy=selected_policy,
        plan=selected_plan,
        result=result,
        policy_hash=HASH,
        plan_hash=HASH,
        metrics_hash=HASH,
    )


def workspace(*options: ResolutionOption) -> ProposalCandidateWorkspace:
    candidate_set = CandidateSet(
        candidate_set_id="candidate-set-1",
        round_index=1,
        options=tuple(sorted(options, key=lambda item: item.option_id)),
        supersedes_candidate_set_id=None,
        created_from_action_ids=(),
        created_from_concession_ids=(),
    )
    return ProposalCandidateWorkspace(
        run_id="run-single",
        proposals=(),
        conflicts=(),
        candidate_set=candidate_set,
        comparison_items=tuple(
            CandidateComparisonItem(
                option=value,
                role_preference_counts={role: RatioCount(numerator=1, denominator=1) for role in ("port", "carrier", "cargo_owner")},
                retained_slot_codes=(),
            )
            for value in candidate_set.options
        ),
    )
