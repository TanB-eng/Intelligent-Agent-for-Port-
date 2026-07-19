from pathlib import Path

import pytest

from app.modules.proposals_candidates import AgentProposal, ReferencePreferenceSet
from app.modules.scenario_data import ScenarioService

from fakes import ROLES, proposal_payload


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def reference(snapshot) -> ReferencePreferenceSet:
    return ReferencePreferenceSet(
        reference_preference_set_id="reference-1",
        scenario_id=snapshot.scenario_id,
        repeat_index=0,
        proposals_by_role={
            role: AgentProposal.model_validate(proposal_payload(role, snapshot))
            for role in ROLES
        },
        preference_set_hash="a" * 64,
    )


def test_enumerator_builds_unique_valid_policies_within_registered_bound() -> None:
    from app.modules.deterministic_engine import validate_policy
    from app.modules.proposals_candidates.candidates import CandidatePolicyEnumerator

    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    enumerator = CandidatePolicyEnumerator()
    policies = enumerator.enumerate(snapshot, reference(snapshot))

    assert 2 <= len(policies) <= 144
    assert enumerator.raw_combination_count <= 144
    assert len({policy.policy_hash for policy in policies}) == len(policies)
    for policy in policies:
        validate_policy(snapshot, policy)


def test_enumerator_fails_instead_of_silently_exceeding_144() -> None:
    from app.modules.proposals_candidates.candidates import (
        CandidateEnumerationError,
        CandidatePolicyEnumerator,
    )

    enumerator = CandidatePolicyEnumerator()
    with pytest.raises(CandidateEnumerationError):
        enumerator._ensure_bound(145)
