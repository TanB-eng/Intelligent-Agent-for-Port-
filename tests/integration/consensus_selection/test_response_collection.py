import asyncio
from pathlib import Path

from app.modules.consensus_selection import ConsensusRepository, ConsensusService
from app.modules.proposals_candidates import CandidateComparisonItem, ProposalCandidateWorkspace
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter

from factories import candidate_set, role_counts
from fakes import ROLES, ScriptedEvaluator, complete_response


class PublicCandidateService:
    def __init__(self, workspace):
        self.workspace = workspace
        self.calls = []

    async def get_workspace(self, run_id: str, round_index: int = 1):
        self.calls.append((run_id, round_index))
        return self.workspace


def make_workspace(*option_ids: str):
    current = candidate_set(*option_ids)
    return ProposalCandidateWorkspace(
        run_id="run-1",
        proposals=(),
        conflicts=(),
        candidate_set=current,
        comparison_items=tuple(
            CandidateComparisonItem(
                option=item,
                role_preference_counts=role_counts(),
                retained_slot_codes=(),
            )
            for item in current.options
        ),
    )


def test_collects_through_public_workspace_and_skips_empty(tmp_path: Path) -> None:
    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        repository = ConsensusRepository(AppPersistenceGateway(database, writer))
        await repository.initialize()
        options = ("option-1", "option-2")
        evaluator = ScriptedEvaluator(
            {role: complete_response(role, ("option-1",), options) for role in ROLES}
        )
        candidates = PublicCandidateService(make_workspace(*options))
        service = ConsensusService(repository)
        workspace, responses = await service.collect("run-1", candidates, evaluator)
        assert candidates.calls == [("run-1", 1)]
        assert tuple(evaluator.calls) == ROLES
        assert len(responses) == 3

        evaluator.calls.clear()
        empty_candidates = PublicCandidateService(make_workspace())
        empty_workspace, empty = await service.collect("run-1", empty_candidates, evaluator)
        assert empty_workspace.candidate_set.options == ()
        assert empty == ()
        assert evaluator.calls == []
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
