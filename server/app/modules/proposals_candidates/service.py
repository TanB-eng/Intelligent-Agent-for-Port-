import asyncio
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from pydantic import ValidationError

from app.core.model_client import OpenAICompatibleClient, StructuredModelRequest
from app.modules.scenario_data import ScenarioSnapshot, canonical_json_sha256

from .models import AgentProposal, AgentRole, ReferencePreferenceSet
from .validation import ProposalValidationError, ProposalValidator


ROLES: tuple[AgentRole, ...] = ("port", "carrier", "cargo_owner")


class StructuredProposalModel(Protocol):
    async def propose(
        self,
        role: AgentRole,
        snapshot: ScenarioSnapshot,
        *,
        repair_errors: tuple[str, ...] = (),
    ) -> dict[str, Any]: ...


class ReferenceRepository(Protocol):
    async def save_reference_set(self, value: ReferencePreferenceSet) -> None: ...


class EventWriter(Protocol):
    async def append(
        self,
        run_id: str,
        stage: str,
        event_type: str,
        summary: str,
        payload: dict[str, Any],
    ) -> Any: ...


class ProposalCollectionError(RuntimeError):
    def __init__(
        self, code: str, message: str, details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details


class OpenAIProposalModel:
    def __init__(self, client: OpenAICompatibleClient) -> None:
        self._client = client

    async def propose(
        self,
        role: AgentRole,
        snapshot: ScenarioSnapshot,
        *,
        repair_errors: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        response = await self._client.complete(
            StructuredModelRequest(
                purpose=f"Return json proposal for {role}",
                prompt_version="proposal-v1",
                input_payload={
                    "agent_role": role,
                    "snapshot": snapshot.model_dump(mode="json"),
                    "repair_errors": repair_errors,
                },
                output_schema_name="AgentProposal",
                max_output_tokens=600,
            )
        )
        payload = dict(response.json_payload)
        payload.setdefault("agent_role", role)
        payload.setdefault("snapshot_hash", snapshot.snapshot_hash)
        payload.setdefault("prompt_version", "proposal-v1")
        payload["model_version"] = response.actual_model_version
        return payload


class ProposalService:
    def __init__(
        self,
        model: StructuredProposalModel,
        repository: ReferenceRepository,
        events: EventWriter,
        validator: ProposalValidator | None = None,
    ) -> None:
        self._model = model
        self._repository = repository
        self._events = events
        self._validator = validator or ProposalValidator()

    async def collect_and_validate(
        self,
        run_id: str,
        snapshot: ScenarioSnapshot,
        *,
        repeat_index: int,
    ) -> ReferencePreferenceSet:
        results = await asyncio.gather(
            *(self._collect_role(role, run_id, snapshot) for role in ROLES),
            return_exceptions=True,
        )
        failures = [item for item in results if isinstance(item, BaseException)]
        if failures:
            first = failures[0]
            if isinstance(first, ProposalCollectionError):
                raise first
            raise ProposalCollectionError(
                "MODEL_UNAVAILABLE",
                "proposal model unavailable",
                {"error_type": type(first).__name__},
            ) from first

        proposals = {
            role: proposal for role, proposal in zip(ROLES, results, strict=True)
        }
        hash_payload = {
            role: [
                {
                    "action_type": action.action_type,
                    "target_entity_ids": sorted(set(action.target_entity_ids)),
                    "parameters": action.parameters.model_dump(mode="json"),
                }
                for action in sorted(
                    proposals[role].actions, key=lambda item: item.action_id
                )
            ]
            for role in ROLES
        }
        preference_hash = canonical_json_sha256(hash_payload)
        reference = ReferencePreferenceSet(
            reference_preference_set_id=f"reference-{preference_hash[:16]}",
            scenario_id=snapshot.scenario_id,
            repeat_index=repeat_index,
            proposals_by_role=proposals,
            preference_set_hash=preference_hash,
        )
        await self._repository.save_reference_set(reference)
        await self._events.append(
            run_id,
            "collect_proposals",
            "proposals_collected",
            "三方结构化提案已收集",
            {
                "reference_preference_set_id": reference.reference_preference_set_id,
                "preference_set_hash": reference.preference_set_hash,
                "proposal_ids": [proposals[role].proposal_id for role in ROLES],
            },
        )
        return reference

    async def _collect_role(
        self,
        role: AgentRole,
        run_id: str,
        snapshot: ScenarioSnapshot,
    ) -> AgentProposal:
        errors: tuple[str, ...] = ()
        for attempt in range(2):
            try:
                payload = await self._model.propose(
                    role, snapshot, repair_errors=errors
                )
                payload = dict(payload)
                payload["run_id"] = run_id
                proposal = AgentProposal.model_validate(payload)
                if proposal.agent_role != role:
                    raise ProposalValidationError(
                        "proposal role mismatch",
                        {"expected": role, "actual": proposal.agent_role},
                    )
                return self._validator.validate(snapshot, proposal)
            except (ValidationError, ProposalValidationError) as error:
                errors = _validation_messages(error)
                if attempt == 1:
                    raise ProposalCollectionError(
                        "VALIDATION_ERROR",
                        "proposal remained invalid after directed repair",
                        {"agent_role": role, "errors": errors},
                    ) from error
            except Exception as error:
                raise ProposalCollectionError(
                    "MODEL_UNAVAILABLE",
                    "proposal model unavailable",
                    {"agent_role": role, "error_type": type(error).__name__},
                ) from error
        raise AssertionError("repair loop exhausted")


def _validation_messages(
    error: ValidationError | ProposalValidationError,
) -> tuple[str, ...]:
    if isinstance(error, ValidationError):
        return tuple(
            f"{'.'.join(str(item) for item in detail['loc'])}: {detail['msg']}"
            for detail in error.errors(include_url=False)
        )
    return (f"{error.details.get('field', 'proposal')}: {error.details}",)
