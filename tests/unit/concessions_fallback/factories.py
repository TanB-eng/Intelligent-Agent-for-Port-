from pathlib import Path

from app.modules.proposals_candidates import (
    AgentProposal,
    CandidateSet,
    Conflict,
    ProposalCandidateWorkspace,
    ReferencePreferenceSet,
)
from app.modules.scenario_data import ScenarioService


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def snapshot():
    return ScenarioService(SCENARIOS).get_scenario("competition-main")


def proposal(role: str) -> AgentProposal:
    frozen = snapshot()
    actions = {
        "port": (
            {
                "action_id": "action-port-priority",
                "action_type": "set_vessel_priority",
                "target_entity_ids": ["vessel-c1", "vessel-c2", "vessel-c3"],
                "source_refs": ["snapshot.vessels"],
                "rationale": "调整船舶优先顺序",
                "parameters": {"ordered_vessel_ids": ["vessel-c1", "vessel-c2", "vessel-c3"]},
            },
            {
                "action_id": "action-port-berth",
                "action_type": "set_berth_preference",
                "target_entity_ids": ["vessel-c1", "berth-c1", "berth-c2"],
                "source_refs": ["snapshot.berths"],
                "rationale": "保留泊位偏好",
                "parameters": {"vessel_id": "vessel-c1", "ordered_berth_ids": ["berth-c1", "berth-c2"]},
            },
            {
                "action_id": "action-port-crane",
                "action_type": "request_crane_count",
                "target_entity_ids": ["vessel-c1"],
                "source_refs": ["snapshot.crane_capacity_calendar"],
                "rationale": "请求三台岸桥",
                "parameters": {"vessel_id": "vessel-c1", "crane_count": 3},
            },
        ),
        "carrier": (
            {
                "action_id": "action-carrier-window",
                "action_type": "request_start_window",
                "target_entity_ids": ["vessel-c1"],
                "source_refs": ["snapshot.vessels"],
                "rationale": "约束开始窗口",
                "parameters": {"vessel_id": "vessel-c1", "earliest_minute": 480, "latest_minute": 600},
            },
        ),
        "cargo_owner": (
            {
                "action_id": "action-cargo-protect",
                "action_type": "protect_cargo_batch",
                "target_entity_ids": ["cargo-c1-medical"],
                "source_refs": ["snapshot.cargo_batches"],
                "rationale": "保护医疗货物",
                "parameters": {"cargo_batch_id": "cargo-c1-medical"},
            },
            {
                "action_id": "action-cargo-order",
                "action_type": "set_cargo_order",
                "target_entity_ids": ["vessel-c1", "cargo-c1-normal", "cargo-c1-medical"],
                "source_refs": ["snapshot.cargo_batches"],
                "rationale": "调整普通货物次序",
                "parameters": {"vessel_id": "vessel-c1", "ordered_batch_ids": ["cargo-c1-normal", "cargo-c1-medical"]},
            },
        ),
    }[role]
    return AgentProposal.model_validate(
        {
            "proposal_id": f"proposal-{role}",
            "run_id": "run-1",
            "agent_role": role,
            "actions": actions,
            "snapshot_hash": frozen.snapshot_hash,
            "prompt_version": "test-v1",
            "model_version": "fake-v1",
        }
    )


def reference() -> ReferencePreferenceSet:
    return ReferencePreferenceSet(
        reference_preference_set_id="reference-1",
        scenario_id="competition-main",
        repeat_index=0,
        proposals_by_role={role: proposal(role) for role in ("port", "carrier", "cargo_owner")},
        preference_set_hash="a" * 64,
    )


def workspace() -> ProposalCandidateWorkspace:
    proposals = tuple(reference().proposals_by_role.values())
    action_ids = tuple(
        action.action_id for item in proposals for action in item.actions
    )
    conflict = Conflict(
        conflict_id="conflict-1",
        conflict_type="preference",
        participant_roles=("port", "carrier", "cargo_owner"),
        action_ids=action_ids,
        resource_ids=("vessel-c1",),
        start_minute=480,
        end_minute=720,
        description="测试冲突",
    )
    candidate_set = CandidateSet(
        candidate_set_id="set-1",
        round_index=1,
        options=(),
        supersedes_candidate_set_id=None,
        created_from_action_ids=action_ids,
        created_from_concession_ids=(),
    )
    return ProposalCandidateWorkspace(
        run_id="run-1",
        proposals=proposals,
        conflicts=(conflict,),
        candidate_set=candidate_set,
        comparison_items=(),
    )
