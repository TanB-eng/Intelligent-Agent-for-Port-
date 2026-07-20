"""Single-round consensus selection and replay."""

from .models import (
    CoordinationOutcome,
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


__all__ = [
    "ConsensusRepository",
    "ConsensusService",
    "CoordinatorSelector",
    "CoordinationOutcome",
    "DecisionTrace",
    "DeterministicFallback",
    "NegotiationResponse",
    "OpenAICoordinatorModel",
    "OverriddenObjection",
    "Rejection",
    "ResponseBatchError",
    "SelectedOption",
    "SingleRoundResult",
    "StaleCandidateSetError",
    "UnknownOptionError",
    "build_coordination_outcome",
    "consensus_option_ids",
    "validate_response_batch",
]
