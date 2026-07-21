from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from fixtures import FakeMonotonicClock, PUBLIC_RESULT_ID, PUBLIC_RUN_ID


def test_reliability_models_are_closed_and_bounded() -> None:
    from app.modules.reliability.models import (
        HeartbeatPayload,
        ModelCallAudit,
        ReliabilityRunState,
        ResumeRunResponse,
    )

    call = ModelCallAudit(
        purpose="proposal_port",
        prompt_version="proposal-v1",
        configured_model="deepseek-chat",
        actual_model_version="deepseek-chat-2026-07",
        input_tokens=20,
        output_tokens=8,
        elapsed_ms=120,
        attempt_kind="initial",
        outcome="success",
    )
    state = ReliabilityRunState(
        run_id="run-1",
        checkpoint_namespace="reliability",
        graph_version="reliability-1",
        next_stage="round_2_complete",
        completed_stages=("round_1_complete",),
        last_completed_event_seq=4,
        elapsed_run_ms=1000,
        elapsed_model_ms=120,
        extra_transport_retry_count=0,
        model_calls=(call,),
    )

    assert state.model_call_count == 1
    assert FakeMonotonicClock()() == 0.0
    assert PUBLIC_RUN_ID.startswith("run-") and PUBLIC_RESULT_ID.startswith("result-")
    assert state.soft_budget_triggered is False
    assert state.hard_budget_triggered is False
    assert ResumeRunResponse(
        run_id="run-1",
        resume_from_stage="round_2_complete",
        last_completed_event_seq=4,
    ).status == "queued"
    assert HeartbeatPayload(run_id="run-1", last_event_seq=4).last_event_seq == 4
    with pytest.raises(ValidationError):
        ReliabilityRunState.model_validate({**state.model_dump(), "unexpected": True})
    with pytest.raises(ValidationError):
        state.model_copy(update={"extra_transport_retry_count": 3}).model_validate(
            {**state.model_dump(), "extra_transport_retry_count": 3}
        )


@pytest.mark.parametrize(
    "field",
    ("prompt", "input_payload", "raw_response", "api_key", "reasoning"),
)
def test_model_audit_rejects_sensitive_fields(field: str) -> None:
    from app.modules.reliability.models import ModelCallAudit

    payload = {
        "purpose": "proposal_port",
        "prompt_version": "proposal-v1",
        "configured_model": "deepseek-chat",
        "actual_model_version": None,
        "input_tokens": 0,
        "output_tokens": 0,
        "elapsed_ms": 10,
        "attempt_kind": "initial",
        "outcome": "transport_error",
        field: "secret",
    }
    with pytest.raises(ValidationError):
        ModelCallAudit.model_validate(payload)
