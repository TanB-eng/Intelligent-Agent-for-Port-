import asyncio
from copy import deepcopy
from pathlib import Path

from app.modules.proposals_candidates import AgentProposal, CandidateService, ReferencePreferenceSet
from app.modules.scenario_data import ScenarioService, canonical_json_sha256

from fakes import ROLES, RecordingCandidateRepository, RecordingEventWriter, proposal_payload


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def make_reference(snapshot, payloads) -> ReferencePreferenceSet:
    proposals = {
        role: AgentProposal.model_validate(payloads[role]) for role in ROLES
    }
    payload = {
        role: [action.model_dump(mode="json") for action in proposals[role].actions]
        for role in ROLES
    }
    return ReferencePreferenceSet(
        reference_preference_set_id=f"reference-{canonical_json_sha256(payload)[:16]}",
        scenario_id=snapshot.scenario_id,
        repeat_index=0,
        proposals_by_role=proposals,
        preference_set_hash=canonical_json_sha256(payload),
    )


async def policy_hashes(snapshot, payloads) -> set[str]:
    repository = RecordingCandidateRepository()
    candidate_set = await CandidateService(
        repository, RecordingEventWriter()
    ).generate("run-1", snapshot, make_reference(snapshot, payloads), round_index=1)
    return {item.policy_hash for item in candidate_set.options}


def test_three_registered_mechanism_ablations_change_candidates() -> None:
    async def exercise() -> None:
        snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
        baseline_payloads = {role: proposal_payload(role, snapshot) for role in ROLES}
        baseline = await policy_hashes(snapshot, baseline_payloads)

        cargo_reduced = deepcopy(baseline_payloads)
        cargo_reduced["cargo_owner"]["actions"] = cargo_reduced["cargo_owner"]["actions"][:1]

        port_changed = deepcopy(baseline_payloads)
        for action in port_changed["port"]["actions"]:
            if action["action_type"] == "set_berth_preference":
                action["parameters"]["ordered_berth_ids"].reverse()

        carrier_reduced = deepcopy(baseline_payloads)
        carrier_reduced["carrier"]["actions"] = [
            action for action in carrier_reduced["carrier"]["actions"]
            if action["action_type"] != "request_start_window"
        ]

        assert await policy_hashes(snapshot, cargo_reduced) != baseline
        assert await policy_hashes(snapshot, port_changed) != baseline
        assert await policy_hashes(snapshot, carrier_reduced) != baseline

    asyncio.run(exercise())
