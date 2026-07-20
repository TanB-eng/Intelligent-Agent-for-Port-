import pytest
from pydantic import ValidationError


def concession_payload(**overrides):
    value = {
        "concession_id": "concession-1",
        "candidate_set_id": "set-1",
        "conflict_id": "conflict-1",
        "owner_agent": "port",
        "target_action_id": "action-port-crane",
        "patch_type": "reduce_crane_one",
        "patch": {"crane_count": 2},
        "predicted_effect": {"crane_count_delta": -1},
    }
    value.update(overrides)
    return value


def test_contract_models_are_closed_and_normalize_ids() -> None:
    from app.modules.concessions_fallback import (
        Concession,
        ConcessionBatchResult,
        ConcessionChoice,
    )

    concession = Concession.model_validate(concession_payload())
    assert concession.patch_type == "reduce_crane_one"
    with pytest.raises(ValidationError):
        Concession.model_validate({**concession_payload(), "unexpected": True})

    choice = ConcessionChoice(
        agent_role="port",
        round_index=1,
        candidate_set_id="set-1",
        selected_concession_id="concession-1",
    )
    assert choice.selected_concession_id == "concession-1"
    with pytest.raises(ValidationError):
        ConcessionChoice.model_validate(
            {**choice.model_dump(mode="json"), "round_index": 2}
        )

    result = ConcessionBatchResult(
        applied=True,
        concession_ids=("concession-2", "concession-1", "concession-1"),
        updated_action_ids=("action-2", "action-1"),
        source_candidate_set_id="set-1",
        result_candidate_set_id=None,
        realized_effect=None,
        error_code=None,
    )
    assert result.concession_ids == ("concession-1", "concession-2")
    with pytest.raises(ValidationError):
        result.model_copy(update={"applied": False}).model_validate(
            {**result.model_dump(mode="json"), "applied": False}
        )


def test_two_round_result_enforces_selected_and_infeasible_terminals() -> None:
    from app.modules.concessions_fallback import TwoRoundCoordinationResult
    from app.modules.consensus_selection import SelectedOption
    from app.modules.deterministic_engine import build_fcfs_policy, build_schedule, simulate
    from factories import snapshot

    frozen = snapshot()
    policy = build_fcfs_policy(frozen)
    simulation = simulate(frozen, build_schedule(frozen, policy))
    selected = SelectedOption(
        option_id="option-1",
        candidate_set_id="set-1",
        selection_mode="deterministic_fallback",
        trigger_reason="no_consensus",
        rationale="确定性兜底",
        objecting_agents=(),
        overridden_objections=(),
        consensus_set_option_ids=(),
    )
    result = TwoRoundCoordinationResult(
        run_id="run-1",
        status="selected",
        round_count=1,
        candidate_set_id="set-1",
        superseded_candidate_set_id=None,
        selected_option=selected,
        applied_concession_ids=(),
        concession_batch_result=None,
        result=simulation,
    )
    assert result.selected_option == selected
    with pytest.raises(ValidationError):
        TwoRoundCoordinationResult.model_validate(
            {
                **result.model_dump(mode="json"),
                "status": "infeasible",
            }
        )
