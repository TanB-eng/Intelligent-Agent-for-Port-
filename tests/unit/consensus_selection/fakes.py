from app.modules.consensus_selection import NegotiationResponse, Rejection


ROLES = ("port", "carrier", "cargo_owner")


def complete_response(
    role: str,
    accepted: tuple[str, ...],
    option_ids: tuple[str, ...],
    *,
    candidate_set_id: str = "set-1",
) -> NegotiationResponse:
    accepted_set = set(accepted)
    return NegotiationResponse(
        response_id=f"response-{role}",
        agent_role=role,
        round_index=1,
        candidate_set_id=candidate_set_id,
        acceptable_option_ids=accepted,
        rejections=tuple(
            Rejection(
                option_id=option_id,
                reason_code="preference_violation",
                blocking_action_ids=("action-1",),
            )
            for option_id in option_ids
            if option_id not in accepted_set
        ),
        selected_concession_id=None,
    )


class ScriptedEvaluator:
    def __init__(self, responses: dict[str, NegotiationResponse]) -> None:
        self.responses = responses
        self.calls: list[str] = []

    async def evaluate(self, role: str, workspace) -> NegotiationResponse:
        self.calls.append(role)
        return self.responses[role]
