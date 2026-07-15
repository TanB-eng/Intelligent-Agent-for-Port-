from copy import deepcopy
from pathlib import Path

from app.modules.deterministic_engine import (
    ExpectedHashes,
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    replay,
    simulate,
)
from app.modules.scenario_data import ScenarioService, canonical_json_sha256

from fixtures.competition_main_golden import (
    EXPECTED_EFFICIENCY_METRICS,
    EXPECTED_METRICS_PAYLOAD,
    EXPECTED_PLAN,
    EXPECTED_PLAN_PAYLOAD,
    EXPECTED_POLICY,
    EXPECTED_POLICY_PAYLOAD,
    METRICS_HASH,
    PLAN_HASH,
    POLICY_HASH,
    SNAPSHOT_HASH,
)


SCENARIO_DIRECTORY = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def competition_main():
    return ScenarioService(SCENARIO_DIRECTORY).get_scenario("competition-main")


def test_competition_main_input_is_frozen_after_horizon_fix() -> None:
    frozen = competition_main()

    assert frozen.scenario_id == "competition-main"
    assert frozen.scenario_version == "1.0.0"
    assert frozen.snapshot_schema_version == "1.2"
    assert frozen.scenario_start_at == "2026-07-15T00:00:00Z"
    assert frozen.overrides.closure_minutes == 480
    assert frozen.planning_horizon_minutes == 4320
    assert frozen.crane_capacity_calendar[-1].end_minute == 4800
    assert all(berth.availability[-1].end_minute == 4800 for berth in frozen.berths)
    assert frozen.snapshot_hash == SNAPSHOT_HASH


def test_competition_main_golden_output_matches_every_literal_field() -> None:
    frozen = competition_main()
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    assert isinstance(plan, RecoveryPlan)
    result = simulate(frozen, plan)

    assert policy.model_dump(mode="json") == EXPECTED_POLICY
    assert plan.model_dump(mode="json") == EXPECTED_PLAN
    assert result.feasible is True
    assert result.infeasible_reasons == ()
    assert result.efficiency_metrics is not None
    assert result.efficiency_metrics.model_dump(mode="json") == (
        EXPECTED_EFFICIENCY_METRICS
    )
    assert result.metrics_version == "metrics-1"
    assert result.metrics_hash == METRICS_HASH


def test_competition_main_literal_payloads_produce_locked_hashes() -> None:
    assert canonical_json_sha256(EXPECTED_POLICY_PAYLOAD) == POLICY_HASH
    assert canonical_json_sha256(EXPECTED_PLAN_PAYLOAD) == PLAN_HASH
    assert canonical_json_sha256(EXPECTED_METRICS_PAYLOAD) == METRICS_HASH


def test_competition_main_hash_layers_use_only_contracted_inputs() -> None:
    changed_policy_payload = deepcopy(EXPECTED_POLICY_PAYLOAD)
    changed_policy_payload["accepted_delay_minutes"]["vessel-c1"] = 330
    changed_policy_hash = canonical_json_sha256(changed_policy_payload)
    assert changed_policy_hash != POLICY_HASH

    unchanged_plan_payload = deepcopy(EXPECTED_PLAN_PAYLOAD)
    assert canonical_json_sha256(unchanged_plan_payload) == PLAN_HASH
    changed_plan_chain = deepcopy(EXPECTED_PLAN_PAYLOAD)
    changed_plan_chain["policy_hash"] = changed_policy_hash
    assert canonical_json_sha256(changed_plan_chain) != PLAN_HASH

    changed_plan_payload = deepcopy(EXPECTED_PLAN_PAYLOAD)
    changed_plan_payload["assignments"][0]["start_minute"] = 481
    changed_plan_hash = canonical_json_sha256(changed_plan_payload)
    assert changed_plan_hash != PLAN_HASH
    assert canonical_json_sha256(EXPECTED_POLICY_PAYLOAD) == POLICY_HASH

    unchanged_metrics_payload = deepcopy(EXPECTED_METRICS_PAYLOAD)
    assert canonical_json_sha256(unchanged_metrics_payload) == METRICS_HASH
    changed_metrics_chain = deepcopy(EXPECTED_METRICS_PAYLOAD)
    changed_metrics_chain["plan_hash"] = changed_plan_hash
    assert canonical_json_sha256(changed_metrics_chain) != METRICS_HASH

    changed_metrics_payload = deepcopy(EXPECTED_METRICS_PAYLOAD)
    changed_metrics_payload["efficiency_metrics"][
        "total_vessel_delay_minutes"
    ] = 811
    assert canonical_json_sha256(changed_metrics_payload) != METRICS_HASH
    assert canonical_json_sha256(EXPECTED_PLAN_PAYLOAD) == PLAN_HASH


def test_competition_main_golden_hashes_replay_successfully() -> None:
    frozen = competition_main()
    policy = build_fcfs_policy(frozen)

    result = replay(
        frozen,
        policy,
        ExpectedHashes(
            policy_hash=POLICY_HASH,
            plan_hash=PLAN_HASH,
            metrics_hash=METRICS_HASH,
        ),
    )

    assert result.all_match is True
