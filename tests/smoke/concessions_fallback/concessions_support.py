from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI


ROOT = Path(__file__).resolve().parents[3]
SERVER_ROOT = ROOT / "server"
for value in (
    SERVER_ROOT,
    ROOT / "tests" / "integration" / "proposals_candidates",
    ROOT / "tests" / "unit" / "proposals_candidates",
):
    if str(value) not in sys.path:
        sys.path.insert(0, str(value))

from regression_harness import generic_reference  # noqa: E402
from fakes import proposal_payload  # noqa: E402
from app.modules.concessions_fallback import (  # noqa: E402
    ConcessionChoice,
    ConcessionRuntime,
    ConcessionService,
)
from app.modules.consensus_selection import NegotiationResponse, Rejection  # noqa: E402
from app.modules.run_api_frontend.persistence import Database  # noqa: E402
from app.modules.run_api_frontend.router import create_router  # noqa: E402
from app.modules.run_api_frontend.service import RunService  # noqa: E402
from app.modules.run_api_frontend.writer import DatabaseWriter  # noqa: E402
from app.modules.scenario_data import ScenarioService  # noqa: E402


ROLES = ("port", "carrier", "cargo_owner")


class GenericProposalModel:
    async def propose(self, role, snapshot, *, repair_errors=()):
        if snapshot.scenario_id == "competition-main":
            return proposal_payload(role, snapshot)
        return generic_reference(snapshot).proposals_by_role[role].model_dump(mode="json")


class NullRepository:
    pass


class FakeEvaluator:
    def __init__(self, competition_snapshot) -> None:
        self.mode = "first_consensus"
        self.snapshot = competition_snapshot
        self.calls = []

    async def evaluate(self, role, workspace):
        self.calls.append((workspace.candidate_set.round_index, role))
        option_ids = tuple(item.option_id for item in workspace.candidate_set.options)
        role_index = ROLES.index(role)
        selected_concession_id = None
        if self.mode in {"second_consensus", "second_fallback"} and workspace.candidate_set.round_index == 1:
            offered = ConcessionService(NullRepository()).preview(
                workspace.run_id, workspace, self.snapshot
            )
            owned = tuple(item for item in offered if item.owner_agent == role)
            selected_concession_id = owned[0].concession_id if owned and role == "port" else None
            accepted = (option_ids[role_index % len(option_ids)],) if option_ids else ()
        elif self.mode in {"first_fallback", "second_fallback"}:
            accepted = (option_ids[role_index % len(option_ids)],) if option_ids else ()
        else:
            accepted = option_ids[:1]
        accepted_set = set(accepted)
        action_ids = workspace.candidate_set.created_from_action_ids[:1]
        return NegotiationResponse(
            response_id=f"response-r{workspace.candidate_set.round_index}-{role}-{workspace.candidate_set.candidate_set_id}"[:64],
            agent_role=role,
            round_index=workspace.candidate_set.round_index,
            candidate_set_id=workspace.candidate_set.candidate_set_id,
            acceptable_option_ids=accepted,
            rejections=tuple(
                Rejection(
                    option_id=option_id,
                    reason_code="preference_violation",
                    blocking_action_ids=action_ids,
                )
                for option_id in option_ids
                if option_id not in accepted_set
            ),
            selected_concession_id=selected_concession_id,
        )


class FakeCoordinator:
    async def choose(self, consensus_ids, workspace, *, repair_errors=()):
        return {"option_id": consensus_ids[0], "rationale": "固定 Module 06 smoke 选择"}


class EmptyChoiceProvider:
    async def choose(self, role, offered, workspace):
        return ConcessionChoice(
            agent_role=role,
            round_index=1,
            candidate_set_id=workspace.candidate_set.candidate_set_id,
            selected_concession_id=None,
        )


def build_app(database_path: Path):
    scenarios = ScenarioService(SERVER_ROOT / "data" / "scenarios")
    competition = scenarios.get_scenario("competition-main")
    database = Database(database_path)
    writer = DatabaseWriter(database)
    service = RunService(scenarios, database, writer)
    evaluator = FakeEvaluator(competition)
    runtime = ConcessionRuntime(
        gateway=service.persistence,
        events=service.events,
        proposal_model=GenericProposalModel(),
        evaluator=evaluator,
        coordinator=FakeCoordinator(),
        choice_provider=EmptyChoiceProvider(),
    )
    service.register_strategy_executor(
        "multi_agent",
        runtime,
        runtime,
        priority=6,
        owner_module="module-06-concessions-fallback",
    )
    app = FastAPI()
    app.include_router(create_router(service), prefix="/api/v1")

    @app.post("/test/concession-mode/{mode}")
    async def set_mode(mode: str):
        evaluator.mode = mode
        return {"mode": mode}

    return app


def run_payload(scenario_id: str = "competition-main", *, force_empty: bool = False) -> dict:
    snapshot = ScenarioService(SERVER_ROOT / "data" / "scenarios").get_scenario(scenario_id)
    overrides = snapshot.overrides.model_dump(mode="json")
    if force_empty:
        overrides["closed_berth_ids"] = [item.berth_id for item in snapshot.berths]
    return {
        "scenario_id": scenario_id,
        "overrides": overrides,
        "strategy": "multi_agent",
        "reference_preference_set_id": None,
    }
