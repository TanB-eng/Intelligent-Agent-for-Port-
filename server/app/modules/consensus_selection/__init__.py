"""Single-round consensus selection and replay."""

from .models import (
    CoordinationOutcome,
    DecisionContext,
    DecisionTrace,
    NegotiationResponse,
    OverriddenObjection,
    Rejection,
    SelectedOption,
    SingleRoundResult,
)
from .persistence import ConsensusRepository
from .service import (
    ConsensusService,
    ResponseBatchError,
    StaleCandidateSetError,
    UnknownOptionError,
    consensus_option_ids,
    validate_response_batch,
)
from .selection import (
    CoordinatorSelector,
    DeterministicFallback,
    OpenAICoordinatorModel,
    build_coordination_outcome,
)
from .workflow import ReplayIntegrityError, ReplayVerifier, SingleRoundSubgraph
from .runtime import ConsensusRuntime, OpenAIOptionEvaluator


async def create_consensus_service(gateway) -> ConsensusService:
    repository = ConsensusRepository(gateway)
    await repository.initialize()
    return ConsensusService(repository)


__all__ = [
    "ConsensusRepository",
    "ConsensusService",
    "ConsensusRuntime",
    "CoordinatorSelector",
    "CoordinationOutcome",
    "DecisionContext",
    "DecisionTrace",
    "DeterministicFallback",
    "NegotiationResponse",
    "OpenAICoordinatorModel",
    "OpenAIOptionEvaluator",
    "OverriddenObjection",
    "Rejection",
    "ReplayIntegrityError",
    "ReplayVerifier",
    "ResponseBatchError",
    "SelectedOption",
    "SingleRoundResult",
    "SingleRoundSubgraph",
    "StaleCandidateSetError",
    "UnknownOptionError",
    "build_coordination_outcome",
    "consensus_option_ids",
    "create_consensus_service",
    "validate_response_batch",
]
