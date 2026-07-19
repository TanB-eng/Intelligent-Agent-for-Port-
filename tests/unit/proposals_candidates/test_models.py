from pathlib import Path

import pytest
from pydantic import ValidationError

from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
from app.modules.scenario_data import ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"
ROLES = ("port", "carrier", "cargo_owner")


def snapshot():
    return ScenarioService(SCENARIOS).get_scenario("competition-main")


def action_payloads() -> list[tuple[str, str, dict]]:
    return [
        ("port", "set_vessel_priority", {"ordered_vessel_ids": ["vessel-c1", "vessel-c2", "vessel-c3"]}),
        ("port", "set_berth_preference", {"vessel_id": "vessel-c1", "ordered_berth_ids": ["berth-c1", "berth-c2"]}),
        ("port", "request_crane_count", {"vessel_id": "vessel-c1", "crane_count": 2}),
        ("carrier", "request_start_window", {"vessel_id": "vessel-c1", "earliest_minute": 480, "latest_minute": 600}),
        ("carrier", "accept_delay", {"vessel_id": "vessel-c1", "max_delay_minutes": 90}),
        ("cargo_owner", "protect_cargo_batch", {"cargo_batch_id": "cargo-c1"}),
        ("cargo_owner", "set_cargo_order", {"vessel_id": "vessel-c1", "ordered_batch_ids": ["cargo-c1", "cargo-c2"]}),
    ]


def proposal(role: str, index: int = 0):
    from app.modules.proposals_candidates import AgentProposal

    role_actions = [item for item in action_payloads() if item[0] == role]
    actions = []
    for offset, (_, action_type, parameters) in enumerate(role_actions):
        target = next(iter(parameters.values()))
        if isinstance(target, list):
            target_ids = target
        else:
            target_ids = [str(target)]
        actions.append(
            {
                "action_id": f"action-{role}-{offset}",
                "action_type": action_type,
                "target_entity_ids": target_ids,
                "source_refs": ["snapshot.vessels"],
                "rationale": "用于恢复方案比较",
                "parameters": parameters,
            }
        )
    return AgentProposal.model_validate(
        {
            "proposal_id": f"proposal-{role}-{index}",
            "run_id": "run-1",
            "agent_role": role,
            "actions": actions,
            "snapshot_hash": snapshot().snapshot_hash,
            "prompt_version": "proposal-v1",
            "model_version": "fake-v1",
        }
    )


def option(candidate_set_id: str = "set-1"):
    from app.modules.proposals_candidates import ResolutionOption

    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    plan = build_schedule(frozen, policy)
    result = simulate(frozen, plan)
    assert plan is not None and result.feasible
    return ResolutionOption(
        option_id="option-1",
        candidate_set_id=candidate_set_id,
        policy=policy,
        plan=plan,
        result=result,
        policy_hash=policy.policy_hash,
        plan_hash=plan.plan_hash,
        metrics_hash=result.metrics_hash,
    )


def test_all_seven_action_variants_are_discriminated_and_strict() -> None:
    from app.modules.proposals_candidates import AgentProposal

    built = [proposal(role) for role in ROLES]
    assert {action.action_type for item in built for action in item.actions} == {
        item[1] for item in action_payloads()
    }

    payload = built[0].model_dump(mode="json")
    payload["actions"][0]["parameters"]["unexpected"] = True
    with pytest.raises(ValidationError):
        AgentProposal.model_validate(payload)


def test_resolution_option_requires_feasible_matching_hashes() -> None:
    from app.modules.proposals_candidates import ResolutionOption

    valid = option()
    with pytest.raises(ValidationError):
        ResolutionOption.model_validate(
            {**valid.model_dump(mode="json"), "policy_hash": "f" * 64}
        )


def test_workspace_pairs_each_option_with_counts_by_option_id() -> None:
    from app.modules.proposals_candidates import (
        CandidateComparisonItem,
        CandidateSet,
        ProposalCandidateWorkspace,
        RatioCount,
    )

    selected = option()
    candidate_set = CandidateSet(
        candidate_set_id="set-1",
        round_index=1,
        options=(selected,),
        supersedes_candidate_set_id=None,
        created_from_action_ids=("action-port-0",),
        created_from_concession_ids=(),
    )
    item = CandidateComparisonItem(
        option=selected,
        role_preference_counts={
            "port": RatioCount(numerator=1, denominator=2),
            "carrier": None,
            "cargo_owner": RatioCount(numerator=1, denominator=1),
        },
        retained_slot_codes=("port_best",),
    )
    workspace = ProposalCandidateWorkspace(
        run_id="run-1",
        proposals=tuple(proposal(role) for role in ROLES),
        conflicts=(),
        candidate_set=candidate_set,
        comparison_items=(item,),
    )
    assert workspace.comparison_items[0].option.option_id == "option-1"

    with pytest.raises(ValidationError):
        ProposalCandidateWorkspace.model_validate(
            {**workspace.model_dump(mode="json"), "comparison_items": []}
        )


def test_candidate_set_allows_explicit_empty_options() -> None:
    from app.modules.proposals_candidates import CandidateSet

    empty = CandidateSet(
        candidate_set_id="set-empty",
        round_index=1,
        options=(),
        supersedes_candidate_set_id=None,
        created_from_action_ids=("action-1",),
        created_from_concession_ids=(),
    )
    assert empty.options == ()
