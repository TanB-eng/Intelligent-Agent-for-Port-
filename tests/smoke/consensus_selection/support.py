from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI


ROOT = Path(__file__).resolve().parents[3]
SERVER_ROOT = ROOT / "server"
for value in (SERVER_ROOT, ROOT / "tests" / "unit" / "proposals_candidates"):
    if str(value) not in sys.path:
        sys.path.insert(0, str(value))

from fakes import ROLES, proposal_payload  # noqa: E402
from app.modules.consensus_selection import NegotiationResponse, Rejection  # noqa: E402
from app.modules.consensus_selection.runtime import ConsensusRuntime  # noqa: E402
from app.modules.proposals_candidates import ProposalCandidateWorkspace  # noqa: E402
from app.modules.run_api_frontend.persistence import Database  # noqa: E402
from app.modules.run_api_frontend.router import create_router  # noqa: E402
from app.modules.run_api_frontend.service import RunService  # noqa: E402
from app.modules.run_api_frontend.writer import DatabaseWriter  # noqa: E402
from app.modules.scenario_data import ScenarioService  # noqa: E402


class FakeProposalModel:
    async def propose(self, role, snapshot, *, repair_errors=()):
        return proposal_payload(role, snapshot)


class FakeEvaluator:
    def __init__(self) -> None:
        self.mode = "coordinator"

    async def evaluate(self, role, workspace: ProposalCandidateWorkspace):
        option_ids = tuple(item.option_id for item in workspace.candidate_set.options)
        if self.mode == "fallback":
            role_index = {name: index for index, name in enumerate(ROLES)}[role]
            accepted = (option_ids[role_index],) if role_index < len(option_ids) else ()
        else:
            accepted = option_ids
        if self.mode == "tamper":
            for option in workspace.candidate_set.options:
                object.__setattr__(option, "policy_hash", "0" * 64)
                object.__setattr__(option, "plan_hash", "1" * 64)
                object.__setattr__(option, "metrics_hash", "2" * 64)
        accepted_set = set(accepted)
        action_ids = workspace.candidate_set.created_from_action_ids[:1]
        return NegotiationResponse(
            response_id=f"response-{role}-{workspace.candidate_set.candidate_set_id}",
            agent_role=role,
            round_index=1,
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
            selected_concession_id=None,
        )


class FakeCoordinator:
    async def choose(self, consensus_ids, workspace, *, repair_errors=()):
        return {"option_id": consensus_ids[-1], "rationale": "固定 smoke 协调选择"}


def build_app(database_path: Path):
    scenarios = ScenarioService(SERVER_ROOT / "data" / "scenarios")
    database = Database(database_path)
    writer = DatabaseWriter(database)
    evaluator = FakeEvaluator()
    runtime = None
    service = RunService(scenarios, database, writer)
    runtime = ConsensusRuntime(
        gateway=service.persistence,
        events=service.events,
        proposal_model=FakeProposalModel(),
        evaluator=evaluator,
        coordinator=FakeCoordinator(),
    )
    service.register_strategy_executor("multi_agent", runtime, runtime)
    app = FastAPI()
    app.include_router(create_router(service), prefix="/api/v1")

    @app.post("/test/consensus-mode/{mode}")
    async def set_mode(mode: str):
        if mode not in {"coordinator", "fallback", "tamper"}:
            return {"error": "unknown mode"}
        evaluator.mode = mode
        return {"mode": mode}

    return app


def run_payload() -> dict:
    return {
        "scenario_id": "competition-main",
        "overrides": {
            "closure_minutes": 480,
            "closed_berth_ids": [],
            "available_crane_count": 4,
        },
        "strategy": "multi_agent",
        "reference_preference_set_id": None,
    }
