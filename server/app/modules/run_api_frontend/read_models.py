from datetime import datetime

from sqlalchemy import func, select

from app.core.contracts import ApiErrorBody
from app.modules.deterministic_engine import SimulationResult
from app.modules.scenario_data import ScenarioSnapshot

from .models import RunDetail, RunListResponse, RunSummary
from .persistence import Database, RunEventRow, RunRow


def row_to_summary(row: RunRow) -> RunSummary:
    return RunSummary(
        run_id=row.run_id,
        scenario_id=row.scenario_id,
        strategy=row.strategy,
        status=row.status,
        stage=row.stage,
        feasible=row.feasible,
        selection_mode=row.selection_mode,
        degraded=row.degraded,
        created_at=datetime.fromisoformat(row.created_at.replace("Z", "+00:00")),
        updated_at=datetime.fromisoformat(row.updated_at.replace("Z", "+00:00")),
    )


async def read_run(database: Database, run_id: str) -> RunDetail | None:
    async with database.sessions() as session:
        row = await session.get(RunRow, run_id)
        if row is None:
            return None
        last_seq = await session.scalar(
            select(func.max(RunEventRow.seq)).where(RunEventRow.run_id == run_id)
        )
        return RunDetail(
            **row_to_summary(row).model_dump(),
            snapshot=ScenarioSnapshot.model_validate(row.snapshot_json),
            selected_option=None,
            result=(
                None
                if row.result_json is None
                else SimulationResult.model_validate(row.result_json)
            ),
            negotiation_responses=(),
            coordination_outcome=None,
            decision_trace=None,
            concessions=(),
            concession_batch_result=None,
            two_round_coordination_result=None,
            last_event_seq=last_seq or 0,
            pause_reason=row.pause_reason,
            failure=(
                None
                if row.failure_json is None
                else ApiErrorBody.model_validate(row.failure_json)
            ),
            replay_mode=row.replay_mode,
        )


async def read_runs(
    database: Database,
    *,
    limit: int,
    offset: int,
    status: str | None,
) -> RunListResponse:
    async with database.sessions() as session:
        filters = () if status is None else (RunRow.status == status,)
        total = await session.scalar(select(func.count()).select_from(RunRow).where(*filters))
        rows = (
            await session.scalars(
                select(RunRow)
                .where(*filters)
                .order_by(RunRow.created_at.desc(), RunRow.run_id.asc())
                .limit(limit)
                .offset(offset)
            )
        ).all()
        return RunListResponse(
            items=tuple(row_to_summary(row) for row in rows),
            total=total or 0,
            limit=limit,
            offset=offset,
        )
