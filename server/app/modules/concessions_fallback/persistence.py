from hashlib import sha256

from sqlalchemy import JSON, Boolean, String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.modules.run_api_frontend.service import AppPersistenceGateway

from .models import Concession, ConcessionBatchResult, TwoRoundCoordinationResult


class ModuleBase(DeclarativeBase):
    pass


class ConcessionRow(ModuleBase):
    __tablename__ = "concessions"

    concession_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    record_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    candidate_set_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    conflict_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    owner_agent: Mapped[str | None] = mapped_column(String(16), nullable=True)
    target_action_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    patch_type: Mapped[str | None] = mapped_column(String(48), nullable=True)
    payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    selected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    applied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    batch_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    coordination_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ConcessionRepository:
    def __init__(self, gateway: AppPersistenceGateway) -> None:
        self._gateway = gateway

    async def initialize(self) -> None:
        async with self._gateway.engine.begin() as connection:
            await connection.run_sync(ModuleBase.metadata.create_all)

    async def save_generated(
        self, run_id: str, concessions: tuple[Concession, ...]
    ) -> None:
        async def command(session) -> None:
            for item in concessions:
                existing = await session.get(ConcessionRow, item.concession_id)
                payload = item.model_dump(mode="json")
                if existing is not None:
                    if existing.run_id != run_id or existing.payload_json != payload:
                        raise ValueError("concession_id already has different content")
                    continue
                session.add(
                    ConcessionRow(
                        concession_id=item.concession_id,
                        run_id=run_id,
                        record_kind="concession",
                        candidate_set_id=item.candidate_set_id,
                        conflict_id=item.conflict_id,
                        owner_agent=item.owner_agent,
                        target_action_id=item.target_action_id,
                        patch_type=item.patch_type,
                        payload_json=payload,
                        selected=False,
                        applied=False,
                    )
                )
            await session.flush()

        await self._gateway.submit(command)

    async def list_for_run(self, run_id: str) -> tuple[Concession, ...]:
        async with self._gateway.sessions() as session:
            rows = (
                await session.scalars(
                    select(ConcessionRow)
                    .where(
                        ConcessionRow.run_id == run_id,
                        ConcessionRow.record_kind == "concession",
                    )
                    .order_by(ConcessionRow.concession_id)
                )
            ).all()
        return tuple(Concession.model_validate(row.payload_json) for row in rows)

    async def get_applied_action_ids(self, run_id: str) -> tuple[str, ...]:
        async with self._gateway.sessions() as session:
            values = (
                await session.scalars(
                    select(ConcessionRow.target_action_id).where(
                        ConcessionRow.run_id == run_id,
                        ConcessionRow.record_kind == "concession",
                        ConcessionRow.applied.is_(True),
                    )
                )
            ).all()
        return tuple(sorted(set(values)))

    async def apply_batch(
        self,
        run_id: str,
        concessions: tuple[Concession, ...],
        result: ConcessionBatchResult,
    ) -> ConcessionBatchResult:
        ids = tuple(item.concession_id for item in concessions)

        async def command(session) -> ConcessionBatchResult:
            rows = (
                await session.scalars(
                    select(ConcessionRow).where(
                        ConcessionRow.run_id == run_id,
                        ConcessionRow.record_kind == "concession",
                        ConcessionRow.concession_id.in_(ids),
                    )
                )
            ).all()
            if len(rows) != len(ids) or any(row.applied for row in rows):
                raise ValueError("concession batch is stale or already applied")
            payload = result.model_dump(mode="json")
            for row in rows:
                row.selected = True
                row.applied = True
                row.batch_result_json = payload
            await session.flush()
            return result

        return await self._gateway.submit(command)

    async def read_bundle(self, run_id: str) -> dict:
        async with self._gateway.sessions() as session:
            rows = (
                await session.scalars(
                    select(ConcessionRow)
                    .where(ConcessionRow.run_id == run_id)
                    .order_by(ConcessionRow.concession_id)
                )
            ).all()
        concession_rows = [row for row in rows if row.record_kind == "concession"]
        batch = next(
            (row.batch_result_json for row in concession_rows if row.batch_result_json),
            None,
        )
        coordination = next(
            (
                row.coordination_result_json
                for row in rows
                if row.coordination_result_json is not None
            ),
            None,
        )
        return {
            "concessions": tuple(row.payload_json for row in concession_rows),
            "concession_batch_result": batch,
            "two_round_coordination_result": coordination,
        }

    async def record_realized_effect(
        self,
        run_id: str,
        *,
        result_candidate_set_id: str,
        realized_effect: dict[str, int],
    ) -> ConcessionBatchResult:
        async def command(session) -> ConcessionBatchResult:
            rows = (
                await session.scalars(
                    select(ConcessionRow).where(
                        ConcessionRow.run_id == run_id,
                        ConcessionRow.record_kind == "concession",
                        ConcessionRow.applied.is_(True),
                    )
                )
            ).all()
            payload = next(
                (row.batch_result_json for row in rows if row.batch_result_json),
                None,
            )
            if payload is None:
                raise ValueError("run has no applied concession batch")
            current = ConcessionBatchResult.model_validate(payload)
            updated = current.model_copy(
                update={
                    "result_candidate_set_id": result_candidate_set_id,
                    "realized_effect": dict(sorted(realized_effect.items())),
                }
            )
            updated_payload = updated.model_dump(mode="json")
            for row in rows:
                row.batch_result_json = updated_payload
            await session.flush()
            return updated

        return await self._gateway.submit(command)

    async def save_coordination_result(
        self, run_id: str, result: TwoRoundCoordinationResult
    ) -> None:
        marker_id = f"coordination-{sha256(run_id.encode('utf-8')).hexdigest()[:16]}"

        async def command(session) -> None:
            row = await session.get(ConcessionRow, marker_id)
            payload = result.model_dump(mode="json")
            if row is None:
                session.add(
                    ConcessionRow(
                        concession_id=marker_id,
                        run_id=run_id,
                        record_kind="coordination",
                        candidate_set_id=None,
                        conflict_id=None,
                        owner_agent=None,
                        target_action_id=None,
                        patch_type=None,
                        payload_json=None,
                        selected=False,
                        applied=False,
                        coordination_result_json=payload,
                    )
                )
            elif row.run_id != run_id or row.record_kind != "coordination":
                raise ValueError("coordination result identity collision")
            elif row.coordination_result_json != payload:
                raise ValueError("coordination result already has different content")
            await session.flush()

        await self._gateway.submit(command)
