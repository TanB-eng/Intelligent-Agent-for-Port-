import pytest
from pydantic import ValidationError


def response(role: str = "port"):
    from app.modules.consensus_selection import NegotiationResponse, Rejection

    return NegotiationResponse(
        response_id=f"response-{role}",
        agent_role=role,
        round_index=1,
        candidate_set_id="set-1",
        acceptable_option_ids=("option-2", "option-1", "option-1"),
        rejections=(
            Rejection(
                option_id="option-3",
                reason_code="preference_violation",
                blocking_action_ids=("action-2", "action-1", "action-1"),
            ),
        ),
        selected_concession_id=None,
    )


def test_response_models_are_closed_and_normalize_stable_sets() -> None:
    value = response()
    assert value.acceptable_option_ids == ("option-1", "option-2")
    assert value.rejections[0].blocking_action_ids == ("action-1", "action-2")
    with pytest.raises(ValidationError):
        value.model_validate({**value.model_dump(mode="json"), "unexpected": True})


def test_response_rejects_overlap_and_round_two_concession_rule() -> None:
    from app.modules.consensus_selection import NegotiationResponse

    payload = response().model_dump(mode="json")
    payload["rejections"][0]["option_id"] = "option-1"
    with pytest.raises(ValidationError):
        NegotiationResponse.model_validate(payload)

    payload = response().model_dump(mode="json")
    payload["round_index"] = 2
    payload["selected_concession_id"] = "concession-1"
    with pytest.raises(ValidationError):
        NegotiationResponse.model_validate(payload)


def test_selection_outcome_trace_and_single_round_are_strict() -> None:
    from app.modules.consensus_selection import (
        CoordinationOutcome,
        DecisionTrace,
        OverriddenObjection,
        SelectedOption,
        SingleRoundResult,
    )
    from factories import option, role_counts

    selected = SelectedOption(
        option_id="option-1",
        candidate_set_id="set-1",
        selection_mode="deterministic_fallback",
        trigger_reason="no_consensus",
        rationale="按确定性最小遗憾顺序选择",
        objecting_agents=("port", "cargo_owner", "port"),
        overridden_objections=(
            OverriddenObjection(
                agent_role="port",
                option_id="option-1",
                reason_code="preference_violation",
            ),
        ),
        consensus_set_option_ids=(),
    )
    assert selected.objecting_agents == ("port", "cargo_owner")
    outcome = CoordinationOutcome(
        stakeholder_acceptance_count=1,
        unanimous_consensus=False,
        objecting_agent_count=2,
        overridden_objection_count=1,
        forced_selection=True,
        applied_concession_count=0,
        role_preference_satisfaction=role_counts(),
        min_role_preference_satisfaction={"numerator": 1, "denominator": 2},
    )
    chosen = option()
    trace = DecisionTrace(
        run_id="run-1",
        proposal_ids=("proposal-3", "proposal-1"),
        conflict_ids=("conflict-1",),
        candidate_set_ids=("set-1",),
        response_ids=("response-port",),
        concession_ids=(),
        selected_option_id=selected.option_id,
        policy_hash=chosen.policy_hash,
        plan_hash=chosen.plan_hash,
        metrics_hash=chosen.metrics_hash,
        event_seq_start=1,
        event_seq_end=4,
        coordination_outcome=outcome,
    )
    assert trace.proposal_ids == ("proposal-1", "proposal-3")
    result = SingleRoundResult(
        run_id="run-1",
        candidate_set_id="set-1",
        status="selected",
        response_ids=("response-port",),
        consensus_set_option_ids=(),
        selected_option=selected,
        event_seq_start=1,
    )
    assert result.selected_option == selected
    with pytest.raises(ValidationError):
        SingleRoundResult.model_validate(
            {**result.model_dump(mode="json"), "status": "no_consensus"}
        )
