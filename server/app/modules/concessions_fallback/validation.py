from dataclasses import dataclass

from app.modules.proposals_candidates import ProposalAction, ReferencePreferenceSet

from .models import AgentRole, Concession, ConcessionChoice


class ConcessionDomainError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ValidatedConcessionBatch:
    concessions: tuple[Concession, ...]
    effective_actions_by_role: dict[AgentRole, tuple[ProposalAction, ...]]


class ConcessionBatchValidator:
    def validate(
        self,
        reference: ReferencePreferenceSet,
        offered: tuple[Concession, ...],
        choices: tuple[ConcessionChoice, ...],
        *,
        already_applied_action_ids: tuple[str, ...] = (),
    ) -> ValidatedConcessionBatch:
        if any(choice.round_index != 1 for choice in choices):
            raise ConcessionDomainError(
                "SECOND_ROUND_CONCESSION_FORBIDDEN",
                "concessions are only valid in round one",
            )
        roles = [choice.agent_role for choice in choices]
        if len(set(roles)) != len(roles):
            raise ConcessionDomainError(
                "CONCESSION_CHOICE_DUPLICATE_ROLE",
                "each role can select at most one concession",
            )
        by_id = {item.concession_id: item for item in offered}
        selected = []
        for choice in choices:
            if choice.selected_concession_id is None:
                continue
            concession = by_id.get(choice.selected_concession_id)
            if concession is None or concession.candidate_set_id != choice.candidate_set_id:
                raise ConcessionDomainError(
                    "INVALID_CONCESSION_CHOICE", "choice is unknown or stale"
                )
            selected.append(concession)
        targets = [item.target_action_id for item in selected]
        if len(set(targets)) != len(targets):
            raise ConcessionDomainError(
                "CONCESSION_BATCH_CONFLICT",
                "multiple concessions target the same action",
            )
        if any(item.owner_agent != choice.agent_role for item, choice in zip(selected, (choice for choice in choices if choice.selected_concession_id is not None))):
            raise ConcessionDomainError(
                "INVALID_CONCESSION_CHOICE", "choice owner does not match role"
            )
        if set(targets) & set(already_applied_action_ids):
            raise ConcessionDomainError(
                "CONCESSION_ALREADY_APPLIED", "action was already conceded"
            )

        effective: dict[AgentRole, list[ProposalAction]] = {
            role: list(proposal.actions)
            for role, proposal in reference.proposals_by_role.items()
        }
        for concession in selected:
            actions = effective[concession.owner_agent]
            index = next(
                (i for i, action in enumerate(actions) if action.action_id == concession.target_action_id),
                None,
            )
            if index is None:
                raise ConcessionDomainError(
                    "INVALID_CONCESSION_CHOICE", "target action is not owned by role"
                )
            action = actions[index]
            updated = _apply_patch(action, concession)
            if updated is None:
                actions.pop(index)
            else:
                actions[index] = updated
        return ValidatedConcessionBatch(
            concessions=tuple(sorted(selected, key=lambda item: item.concession_id)),
            effective_actions_by_role={
                role: tuple(actions) for role, actions in effective.items()
            },
        )


def _apply_patch(action: ProposalAction, concession: Concession) -> ProposalAction | None:
    parameters = action.parameters
    if concession.patch_type == "reduce_crane_one":
        value = concession.patch.get("crane_count")
        if action.action_type != "request_crane_count" or value != parameters.crane_count - 1 or value < 1:
            raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "invalid crane relaxation")
        return action.model_copy(update={"parameters": parameters.model_copy(update={"crane_count": value})})
    if concession.patch_type == "extend_window_30":
        if action.action_type == "request_start_window":
            value = concession.patch.get("latest_minute")
            if value != parameters.latest_minute + 30:
                raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "invalid window relaxation")
            return action.model_copy(update={"parameters": parameters.model_copy(update={"latest_minute": value})})
        if action.action_type == "accept_delay":
            value = concession.patch.get("max_delay_minutes")
            if value != parameters.max_delay_minutes + 30:
                raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "invalid delay relaxation")
            return action.model_copy(update={"parameters": parameters.model_copy(update={"max_delay_minutes": value})})
        raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "window patch targets wrong action")
    if concession.patch_type == "remove_berth_preference":
        if action.action_type != "set_berth_preference":
            raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "berth patch targets wrong action")
        return None
    if concession.patch_type == "lower_vessel_priority_one":
        if action.action_type != "set_vessel_priority":
            raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "priority patch targets wrong action")
        values = list(parameters.ordered_vessel_ids)
        vessel_id = concession.patch.get("vessel_id")
        position = values.index(vessel_id) if vessel_id in values else -1
        if position < 0 or position >= len(values) - 1:
            raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "vessel cannot be lowered")
        values[position], values[position + 1] = values[position + 1], values[position]
        return action.model_copy(update={"parameters": parameters.model_copy(update={"ordered_vessel_ids": tuple(values)})})
    if concession.patch_type == "lower_non_emergency_cargo_one":
        if action.action_type != "set_cargo_order":
            raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "cargo patch targets wrong action")
        values = list(parameters.ordered_batch_ids)
        cargo_id = concession.patch.get("cargo_batch_id")
        position = values.index(cargo_id) if cargo_id in values else -1
        if position < 0 or position >= len(values) - 1:
            raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "cargo cannot be lowered")
        values[position], values[position + 1] = values[position + 1], values[position]
        return action.model_copy(update={"parameters": parameters.model_copy(update={"ordered_batch_ids": tuple(values)})})
    raise ConcessionDomainError("INVALID_CONCESSION_PATCH", "unknown patch type")
