from pathlib import Path

from app.modules.proposals_candidates import AgentProposal, ReferencePreferenceSet
from app.modules.scenario_data import ScenarioService

from fakes import ROLES, proposal_payload


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def reference_with_payloads(payloads: dict[str, dict]) -> ReferencePreferenceSet:
    proposals = {role: AgentProposal.model_validate(payloads[role]) for role in ROLES}
    return ReferencePreferenceSet(
        reference_preference_set_id="reference-1",
        scenario_id="competition-main",
        repeat_index=0,
        proposals_by_role=proposals,
        preference_set_hash="a" * 64,
    )


def test_detector_finds_stable_berth_and_crane_conflicts() -> None:
    from app.modules.proposals_candidates.conflicts import ConflictDetector

    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    payloads = {role: proposal_payload(role, snapshot) for role in ROLES}
    reference = reference_with_payloads(payloads)
    first = ConflictDetector().detect(snapshot, reference)
    second = ConflictDetector().detect(snapshot, reference)

    assert first == second
    assert tuple(item.conflict_id for item in first) == tuple(
        sorted(item.conflict_id for item in first)
    )
    assert {item.conflict_type for item in first} >= {"berth", "crane"}
    assert all(item.action_ids and item.participant_roles for item in first)


def test_detector_covers_time_window_and_preference_conflicts() -> None:
    from app.modules.proposals_candidates.conflicts import ConflictDetector

    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    payloads = {role: proposal_payload(role, snapshot) for role in ROLES}
    carrier_window = payloads["carrier"]["actions"][0]["parameters"]
    carrier_window.update({"earliest_minute": 450, "latest_minute": 470})
    cargo_order = payloads["cargo_owner"]["actions"][1]["parameters"]
    cargo_order["ordered_batch_ids"] = ["cargo-c1-normal", "cargo-c1-medical"]
    reference = reference_with_payloads(payloads)

    kinds = {item.conflict_type for item in ConflictDetector().detect(snapshot, reference)}
    assert {"time_window", "preference"} <= kinds
