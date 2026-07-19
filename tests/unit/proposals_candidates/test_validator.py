from pathlib import Path

import pytest

from app.modules.proposals_candidates import AgentProposal
from app.modules.scenario_data import ScenarioService

from fakes import proposal_payload


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


def test_validator_accepts_role_owned_snapshot_bound_actions() -> None:
    from app.modules.proposals_candidates.validation import ProposalValidator

    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    validator = ProposalValidator()
    for role in ("port", "carrier", "cargo_owner"):
        value = AgentProposal.model_validate(proposal_payload(role, snapshot))
        assert validator.validate(snapshot, value) == value


@pytest.mark.parametrize(
    ("role", "invalid"),
    [
        ("carrier", "unauthorized"),
        ("port", "unknown_entity"),
        ("port", "stale_hash"),
        ("cargo_owner", "bad_order"),
    ],
)
def test_validator_rejects_bounded_invalid_proposals(role: str, invalid: str) -> None:
    from app.modules.proposals_candidates.validation import (
        ProposalValidationError,
        ProposalValidator,
    )

    snapshot = ScenarioService(SCENARIOS).get_scenario("competition-main")
    value = AgentProposal.model_validate(proposal_payload(role, snapshot, invalid=invalid))
    with pytest.raises(ProposalValidationError) as captured:
        ProposalValidator().validate(snapshot, value)
    assert captured.value.code == "VALIDATION_ERROR"
    assert captured.value.details
