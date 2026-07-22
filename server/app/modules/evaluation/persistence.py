from collections.abc import Iterable

from sqlalchemy import ForeignKey, JSON, String, UniqueConstraint, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.modules.run_api_frontend.service import AppPersistenceGateway

from .models import (
    EvaluationObservationArchive,
    EvaluationReport,
    EvaluationReportRecord,
    EvaluationResult,
    EvaluationRun,
    StrategyRunArchive,
)


class ModuleBase(DeclarativeBase):
    pass


class EvaluationRunRow(ModuleBase):
    __tablename__ = "evaluation_runs"

    evaluation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    completed_at: Mapped[str | None] = mapped_column(String(32), index=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class EvaluationResultRow(ModuleBase):
    __tablename__ = "evaluation_results"
    __table_args__ = (
        UniqueConstraint(
            "evaluation_id",
            "strategy",
            "scenario_id",
            "repeat_index",
            name="uq_evaluation_result_observation",
        ),
    )

    evaluation_result_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    evaluation_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("evaluation_runs.evaluation_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    strategy: Mapped[str] = mapped_column(String(16), nullable=False)
    scenario_id: Mapped[str] = mapped_column(String(64), nullable=False)
    repeat_index: Mapped[int] = mapped_column(nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class EvaluationReportRow(ModuleBase):
    __tablename__ = "evaluation_reports"

    evaluation_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("evaluation_runs.evaluation_id", ondelete="CASCADE"),
        primary_key=True,
    )
    completed_at: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class EvaluationRepository:
    def __init__(self, gateway: AppPersistenceGateway) -> None:
        self._gateway = gateway

    async def initialize(self) -> None:
        async with self._gateway.engine.begin() as connection:
            await connection.run_sync(ModuleBase.metadata.create_all)

    async def create_run(self, value: EvaluationRun) -> None:
        async def command(session) -> None:
            session.add(
                EvaluationRunRow(
                    evaluation_id=value.evaluation_id,
                    status=value.status,
                    completed_at=(
                        value.completed_at.isoformat()
                        if value.completed_at is not None
                        else None
                    ),
                    payload_json=value.model_dump(mode="json"),
                )
            )
            await session.flush()

        await self._gateway.submit(command)

    async def get_run(self, evaluation_id: str) -> EvaluationRun | None:
        async with self._gateway.sessions() as session:
            row = await session.get(EvaluationRunRow, evaluation_id)
            return EvaluationRun.model_validate(row.payload_json) if row else None

    async def update_run(self, value: EvaluationRun) -> None:
        async def command(session) -> None:
            row = await session.get(EvaluationRunRow, value.evaluation_id)
            if row is None:
                raise ValueError("evaluation run does not exist")
            row.status = value.status
            row.completed_at = (
                value.completed_at.isoformat()
                if value.completed_at is not None
                else None
            )
            row.payload_json = value.model_dump(mode="json")
            await session.flush()

        await self._gateway.submit(command)

    async def save_results(self, values: Iterable[EvaluationResult]) -> None:
        ordered = tuple(
            sorted(values, key=lambda item: item.evaluation_result_id)
        )

        async def command(session) -> None:
            session.add_all(
                EvaluationResultRow(
                    evaluation_result_id=value.evaluation_result_id,
                    evaluation_id=value.evaluation_id,
                    strategy=value.strategy,
                    scenario_id=value.scenario_id,
                    repeat_index=value.repeat_index,
                    payload_json=value.model_dump(mode="json"),
                )
                for value in ordered
            )
            await session.flush()

        await self._gateway.submit(command)

    async def list_results(self, evaluation_id: str) -> tuple[EvaluationResult, ...]:
        async with self._gateway.sessions() as session:
            rows = (
                await session.scalars(
                    select(EvaluationResultRow)
                    .where(EvaluationResultRow.evaluation_id == evaluation_id)
                    .order_by(EvaluationResultRow.evaluation_result_id)
                )
            ).all()
        return tuple(EvaluationResult.model_validate(row.payload_json) for row in rows)

    async def publish_report(self, value: EvaluationReport) -> None:
        completed_at = value.evaluation.completed_at
        if completed_at is None:
            raise ValueError("evaluation report requires completed_at")

        async def command(session) -> None:
            session.add(
                EvaluationReportRow(
                    evaluation_id=value.evaluation.evaluation_id,
                    completed_at=completed_at.isoformat(),
                    payload_json=value.model_dump(mode="json"),
                )
            )
            await session.flush()

        await self._gateway.submit(command)

    async def publish_completed_report(
        self,
        report: EvaluationReport,
        runs: StrategyRunArchive,
        observations: EvaluationObservationArchive,
    ) -> None:
        from .runner import validate_source_groups

        values = observations.observations
        validate_source_groups(values)
        evaluation_id = report.evaluation.evaluation_id
        if any(item.evaluation_id != evaluation_id for item in values):
            raise ValueError("report observation evaluation mismatch")
        if len(report.evaluation.actual_model_versions) != 1:
            raise ValueError("report requires one actual model version")
        if not report.preference_set_hash_check_passed:
            raise ValueError("report requires source hash validation")
        record = EvaluationReportRecord(
            report=report,
            strategy_run_ids=tuple(sorted(item.strategy_run_id for item in runs.runs)),
            observation_ids=tuple(sorted(item.evaluation_result_id for item in values)),
            reference_preference_set_ids=tuple(
                sorted({item.reference_preference_set_id for item in values})
            ),
            preference_set_hashes=tuple(sorted({item.preference_set_hash for item in values})),
            snapshot_hashes=tuple(sorted({item.snapshot_hash for item in values})),
            evaluation_config_hash=report.evaluation.evaluation_config_hash,
        )
        completed_at = report.evaluation.completed_at
        if completed_at is None:
            raise ValueError("evaluation report requires completed_at")

        async def command(session) -> None:
            run_row = await session.get(EvaluationRunRow, evaluation_id)
            if run_row is None or EvaluationRun.model_validate(run_row.payload_json) != report.evaluation:
                raise ValueError("persisted evaluation does not match report")
            stored_rows = (
                await session.scalars(
                    select(EvaluationResultRow)
                    .where(EvaluationResultRow.evaluation_id == evaluation_id)
                    .order_by(EvaluationResultRow.evaluation_result_id)
                )
            ).all()
            stored = tuple(EvaluationResult.model_validate(row.payload_json) for row in stored_rows)
            if tuple(sorted(values, key=lambda item: item.evaluation_result_id)) != stored:
                raise ValueError("persisted observations do not match report")
            session.add(
                EvaluationReportRow(
                    evaluation_id=evaluation_id,
                    completed_at=completed_at.isoformat(),
                    payload_json=record.model_dump(mode="json"),
                )
            )
            await session.flush()

        await self._gateway.submit(command)

    async def get_latest_report(self) -> EvaluationReport | None:
        async with self._gateway.sessions() as session:
            row = await session.scalar(
                select(EvaluationReportRow).order_by(
                    EvaluationReportRow.completed_at.desc(),
                    EvaluationReportRow.evaluation_id.asc(),
                )
            )
        if row is None:
            return None
        if "report" in row.payload_json:
            return EvaluationReportRecord.model_validate(row.payload_json).report
        return EvaluationReport.model_validate(row.payload_json)
