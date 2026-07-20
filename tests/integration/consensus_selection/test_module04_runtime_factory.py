import asyncio
from pathlib import Path

import app.modules.proposals_candidates as public_module
from app.modules.proposals_candidates import CandidateService, ProposalService
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter


class Events:
    async def append(self, run_id, stage, event_type, summary, payload):
        return None


def test_module04_public_factory_keeps_repository_private(tmp_path: Path) -> None:
    async def exercise() -> None:
        database = Database(tmp_path / "app.db")
        await database.initialize()
        writer = DatabaseWriter(database)
        await writer.start()
        gateway = AppPersistenceGateway(database, writer)
        proposal_service, candidate_service = await public_module.create_candidate_runtime(
            gateway,
            Events(),
            object(),
        )
        assert isinstance(proposal_service, ProposalService)
        assert isinstance(candidate_service, CandidateService)
        assert not hasattr(public_module, "ProposalCandidateRepository")
        await writer.stop()
        await database.dispose()

    asyncio.run(exercise())
