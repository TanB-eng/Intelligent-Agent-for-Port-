import asyncio
import json
from pathlib import Path

from app.modules.proposals_candidates import (
    AgentProposal,
    CandidateService,
    ReferencePreferenceSet,
)
from app.modules.scenario_data import ScenarioService, canonical_json_sha256

from fakes import RecordingCandidateRepository, RecordingEventWriter


ROOT = Path(__file__).resolve().parents[3]
SCENARIOS = ROOT / "server" / "data" / "scenarios"
ARTIFACT = ROOT / "tests" / "artifacts" / "candidate-pareto-sizes.json"
ROLES = ("port", "carrier", "cargo_owner")


def generic_reference(snapshot) -> ReferencePreferenceSet:
    first_vessel = snapshot.vessels[0]
    batches = tuple(
        item for item in snapshot.cargo_batches if item.vessel_id == first_vessel.vessel_id
    )
    actions = {
        "port": [{
            "action_id": "action-port-priority", "action_type": "set_vessel_priority",
            "target_entity_ids": [item.vessel_id for item in snapshot.vessels],
            "source_refs": ["snapshot.vessels"], "rationale": "按稳定船舶顺序恢复",
            "parameters": {"ordered_vessel_ids": [item.vessel_id for item in snapshot.vessels]},
        }],
        "carrier": [{
            "action_id": "action-carrier-window", "action_type": "request_start_window",
            "target_entity_ids": [first_vessel.vessel_id], "source_refs": ["snapshot.vessels"],
            "rationale": "使用场景目标恢复窗口", "parameters": {
                "vessel_id": first_vessel.vessel_id,
                "earliest_minute": first_vessel.desired_recovery_window.start_minute,
                "latest_minute": first_vessel.desired_recovery_window.end_minute,
            },
        }],
        "cargo_owner": [{
            "action_id": "action-cargo-order", "action_type": "set_cargo_order",
            "target_entity_ids": [first_vessel.vessel_id, *[item.cargo_batch_id for item in batches]],
            "source_refs": ["snapshot.cargo_batches"], "rationale": "保持场景货物顺序",
            "parameters": {"vessel_id": first_vessel.vessel_id, "ordered_batch_ids": [item.cargo_batch_id for item in batches]},
        }],
    }
    proposals = {
        role: AgentProposal.model_validate({
            "proposal_id": f"proposal-{role}", "run_id": "run-regression", "agent_role": role,
            "actions": actions[role], "snapshot_hash": snapshot.snapshot_hash,
            "prompt_version": "regression-v1", "model_version": "fake-v1",
        })
        for role in ROLES
    }
    hash_payload = {role: actions[role] for role in ROLES}
    preference_hash = canonical_json_sha256(hash_payload)
    return ReferencePreferenceSet(
        reference_preference_set_id=f"reference-{preference_hash[:16]}",
        scenario_id=snapshot.scenario_id,
        repeat_index=0,
        proposals_by_role=proposals,
        preference_set_hash=preference_hash,
    )


async def generate_sizes() -> dict[str, int]:
    scenarios = ScenarioService(SCENARIOS)
    result = {}
    for summary in scenarios.list_scenarios():
        if summary.preset_kind != "regression":
            continue
        snapshot = scenarios.get_scenario(summary.scenario_id)
        repository = RecordingCandidateRepository()
        await CandidateService(repository, RecordingEventWriter()).generate(
            "run-regression", snapshot, generic_reference(snapshot), round_index=1
        )
        result[summary.scenario_id] = sum(
            1
            for item in repository.published[0]["evaluations"]
            if item.result.feasible and not item.pareto_dominated
        )
    return dict(sorted(result.items()))


if __name__ == "__main__":
    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    ARTIFACT.write_text(
        json.dumps(asyncio.run(generate_sizes()), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
