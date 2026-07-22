import asyncio

from app.core.model_client import StructuredModelResponse

from factories import option, reference, workspace


class RecordingClient:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.requests = []

    async def complete(self, request):
        self.requests.append(request)
        return StructuredModelResponse(
            json_payload=self.payloads.pop(0),
            configured_model="configured-model",
            actual_model_version="actual-model-v1",
            input_tokens=11,
            output_tokens=7,
            elapsed_ms=13,
        )


def test_openai_single_agent_adapter_uses_closed_selection_request() -> None:
    from app.modules.evaluation.model_adapters import OpenAISingleAgentModel

    selected = option()
    source_workspace = workspace(selected)
    client = RecordingClient([{"option_id": selected.option_id}])
    model = OpenAISingleAgentModel(client, max_output_tokens=600)

    payload = asyncio.run(
        model.select(
            source_workspace,
            reference({}),
            repair_errors=("option_id is invalid",),
        )
    )

    assert payload == {"option_id": selected.option_id}
    request = client.requests[0]
    assert request.purpose == "evaluation_single_agent_selection"
    assert request.prompt_version == "single-selection-v1"
    assert request.output_schema_name == "EvaluationSingleSelection"
    assert request.max_output_tokens == 600
    assert request.input_payload["repair_errors"] == ["option_id is invalid"]
    assert request.input_payload["candidate_workspace"]["run_id"] == source_workspace.run_id
    assert "api_key" not in request.model_dump_json().lower()


def test_openai_single_agent_adapter_uses_closed_role_evaluation_request() -> None:
    from app.modules.evaluation.model_adapters import OpenAISingleAgentModel

    selected = option()
    client = RecordingClient([{"accepted": True, "rationale": "accepted"}])
    model = OpenAISingleAgentModel(client, max_output_tokens=600)

    payload = asyncio.run(
        model.evaluate("carrier", selected, reference({}))
    )

    assert payload == {"accepted": True, "rationale": "accepted"}
    request = client.requests[0]
    assert request.purpose == "evaluation_single_agent_role_evaluation"
    assert request.prompt_version == "single-role-evaluation-v1"
    assert request.output_schema_name == "EvaluationRoleEvaluation"
    assert request.input_payload["agent_role"] == "carrier"
    assert request.input_payload["selected_option"]["option_id"] == selected.option_id
