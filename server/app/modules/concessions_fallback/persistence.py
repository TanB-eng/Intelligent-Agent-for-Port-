from sqlalchemy import JSON, Boolean, String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.modules.run_api_frontend.service import AppPersistenceGateway

from .models import Concession, ConcessionBatchResult


class ModuleBase(DeclarativeBase):
    pass


class ConcessionRow(ModuleBase):
    __tablename__ = "concessions"

    concession_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    candidate_set_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    conflict_id: Mapped[str] = mapped_column(String(64), nullable=False)
    owner_agent: Mapped[str] = mapped_column(String(16), nullable=False)
    target_action_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    patch_type: Mapped[str] = mapped_column(String(48), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    selected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    applied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    batch_result_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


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
                    .where(ConcessionRow.run_id == run_id)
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
        batch = next((row.batch_result_json for row in rows if row.batch_result_json), None)
        return {
            "concessions": tuple(row.payload_json for row in rows),
            "concession_batch_result": batch,
            "two_round_coordination_result": None,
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
