"""Proposal validation and deterministic candidate generation."""

from .models import (
    AcceptDelay,
    AgentProposal,
    CandidateComparisonItem,
    CandidateEvaluation,
    CandidateSet,
    Conflict,
    ProposalAction,
    ProposalCandidateWorkspace,
    ProtectCargoBatch,
    RatioCount,
    ReferencePreferenceSet,
    RequestCraneCount,
    RequestStartWindow,
    ResolutionOption,
    SetBerthPreference,
    SetCargoOrder,
    SetVesselPriority,
)
from .service import OpenAIProposalModel, ProposalCollectionError, ProposalService
from .candidates import CandidateEnumerationError, CandidatePolicyEnumerator
from .candidate_service import CandidateIntegrityError, CandidateService
from .conflicts import ConflictDetector
from .validation import ProposalValidationError, ProposalValidator


async def create_candidate_runtime(gateway, events, proposal_model):
    """Build public Module 04 services while keeping persistence private."""
    from .persistence import ProposalCandidateRepository

    repository = ProposalCandidateRepository(gateway)
    await repository.initialize()
    return (
        ProposalService(proposal_model, repository, events),
        CandidateService(repository, events),
    )


__all__ = [
    "AcceptDelay",
    "AgentProposal",
    "CandidateComparisonItem",
    "CandidateEvaluation",
    "CandidateEnumerationError",
    "CandidatePolicyEnumerator",
    "CandidateIntegrityError",
    "CandidateService",
    "CandidateSet",
    "Conflict",
    "ConflictDetector",
    "ProposalAction",
    "ProposalCandidateWorkspace",
    "ProposalCollectionError",
    "ProposalService",
    "ProtectCargoBatch",
    "RatioCount",
    "ReferencePreferenceSet",
    "RequestCraneCount",
    "RequestStartWindow",
    "ResolutionOption",
    "SetBerthPreference",
    "SetCargoOrder",
    "SetVesselPriority",
    "OpenAIProposalModel",
    "ProposalValidationError",
    "ProposalValidator",
    "create_candidate_runtime",
]
