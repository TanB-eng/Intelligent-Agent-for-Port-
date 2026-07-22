import asyncio
import json

from app.modules.evaluation import CostAudit
from app.modules.evaluation.cli import run_cli
from app.modules.evaluation.persistence import EvaluationRepository
from app.modules.run_api_frontend.persistence import Database
from app.modules.run_api_frontend.service import AppPersistenceGateway
from app.modules.run_api_frontend.writer import DatabaseWriter

from test_publication import publication_values


def test_zero_cost_cli_archives_70_90_publishes_and_restarts(tmp_path) -> None:
    database_path = tmp_path / "app.db"
    observed = {}

    class Runner:
        async def run(self):
            database = Database(database_path)
            await database.initialize()
            writer = DatabaseWriter(database)
            await writer.start()
            repository = EvaluationRepository(AppPersistenceGateway(database, writer))
            await repository.initialize()
            run, runs, observations, report = publication_values()
            await repository.create_run(run)
            await repository.save_results(observations.observations)
            await repository.publish_completed_report(report, runs, observations)
            observed["runs"] = len(runs.runs)
            observed["observations"] = len(observations.observations)
            observed["source_groups"] = len({(item.scenario_id, item.repeat_index, item.preference_set_hash, item.snapshot_hash) for item in observations.observations})
            await writer.stop()
            await database.dispose()

            restarted = Database(database_path)
            await restarted.initialize()
            restarted_writer = DatabaseWriter(restarted)
            await restarted_writer.start()
            restarted_repository = EvaluationRepository(AppPersistenceGateway(restarted, restarted_writer))
            await restarted_repository.initialize()
            observed["latest"] = (await restarted_repository.get_latest_report()).evaluation.evaluation_id
            await restarted_writer.stop()
            await restarted.dispose()
            return CostAudit(mode="fake", estimated_cost_cents=0, actual_cost_cents=0)

    config = {
        "mode": "fake", "scenario_ids": [f"scenario-{index}" for index in range(10)],
        "concurrency": 2, "model_name": "evaluation-fake",
        "max_input_tokens_per_call": 4000, "max_output_tokens_per_call": 600,
        "input_cost_cents_per_1k_tokens": 1, "output_cost_cents_per_1k_tokens": 2,
    }
    config_path = tmp_path / "evaluation.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    output = []
    code = run_cli(
        ["--config", str(config_path)],
        environ={},
        real_client_factory=lambda *args: (_ for _ in ()).throw(AssertionError("network")),
        runner_factory=lambda config, client: Runner(),
        output=output.append,
    )
    assert code == 0
    assert observed == {"runs": 70, "observations": 90, "source_groups": 30, "latest": "evaluation-1"}
    assert output[-1] == "status=completed mode=fake estimated_cost_cents=0 actual_cost_cents=0"
