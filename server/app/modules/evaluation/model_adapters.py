from app.core.model_client import StructuredModelRequest


class OpenAISingleAgentModel:
    def __init__(self, client, *, max_output_tokens: int) -> None:
        self._client = client
        self._max_output_tokens = max_output_tokens

    async def select(self, workspace, reference, *, repair_errors=()):
        response = await self._client.complete(
            StructuredModelRequest(
                purpose="evaluation_single_agent_selection",
                prompt_version="single-selection-v1",
                input_payload={
                    "candidate_workspace": workspace.model_dump(mode="json"),
                    "reference_preference_set": reference.model_dump(mode="json"),
                    "repair_errors": list(repair_errors),
                },
                output_schema_name="EvaluationSingleSelection",
                max_output_tokens=self._max_output_tokens,
            )
        )
        return response.json_payload

    async def evaluate(self, role, selected_option, reference):
        response = await self._client.complete(
            StructuredModelRequest(
                purpose="evaluation_single_agent_role_evaluation",
                prompt_version="single-role-evaluation-v1",
                input_payload={
                    "agent_role": role,
                    "selected_option": selected_option.model_dump(mode="json"),
                    "reference_preference_set": reference.model_dump(mode="json"),
                },
                output_schema_name="EvaluationRoleEvaluation",
                max_output_tokens=self._max_output_tokens,
            )
        )
        return response.json_payload
