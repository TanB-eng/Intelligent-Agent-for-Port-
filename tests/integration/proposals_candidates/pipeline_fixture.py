from pathlib import Path

from app.modules.proposals_candidates import CandidateService, ProposalService
from app.modules.proposals_candidates.persistence import ProposalCandidateRepository
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway, RunService
from app.modules.run_api_frontend.writer import DatabaseWriter, RunEventWriter
from app.modules.scenario_data import ScenarioService

from fakes import ROLES, ScriptedProposalModel, proposal_payload


SCENARIOS = Path(__file__).resolve().parents[3] / "server" / "data" / "scenarios"


async def run_pipeline(database_path: Path):
    scenarios = ScenarioService(SCENARIOS)
    snapshot = scenarios.get_scenario("competition-main")
    database = Database(database_path)
    await database.initialize()
    writer = DatabaseWriter(database)
    await writer.start()
    await writer.create_run(
        run_id="run-1",
        scenario_id=snapshot.scenario_id,
        strategy="fcfs",
        snapshot_json=snapshot.model_dump(mode="json"),
        snapshot_hash=snapshot.snapshot_hash,
        created_at="2026-07-19T00:00:00Z",
    )
    events = RunEventWriter(writer)
    repository = ProposalCandidateRepository(
        AppPersistenceGateway(database, writer)
    )
    await repository.initialize()
    reference = await ProposalService(
        ScriptedProposalModel(
            {role: [proposal_payload(role, snapshot)] for role in ROLES}
        ),
        repository,
        events,
    ).collect_and_validate("run-1", snapshot, repeat_index=0)
    candidates = CandidateService(repository, events)
    candidate_set = await candidates.generate(
        "run-1", snapshot, reference, round_index=1
    )
    workspace = await candidates.get_workspace("run-1", 1)
    detail = await RunService(scenarios, database, writer).get_run("run-1")
    return database, writer, reference, candidate_set, workspace, detail
