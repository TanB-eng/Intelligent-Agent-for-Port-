from sqlalchemy import JSON, Integer, String, UniqueConstraint, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.modules.run_api_frontend.service import AppPersistenceGateway

from .models import DecisionTrace, NegotiationResponse, SelectedOption


class ModuleBase(DeclarativeBase):
    pass


class NegotiationResponseRow(ModuleBase):
    __tablename__ = "negotiation_responses"
    __table_args__ = (
        UniqueConstraint("run_id", "candidate_set_id", "agent_role", name="uq_response_run_set_role"),
    )

    response_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    candidate_set_id: Mapped[str] = mapped_column(String(64), nullable=False)
    round_index: Mapped[int] = mapped_column(Integer, nullable=False)
    agent_role: Mapped[str] = mapped_column(String(16), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class SelectedOptionRow(ModuleBase):
    __tablename__ = "selected_options"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    candidate_set_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    option_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class DecisionTraceRow(ModuleBase):
    __tablename__ = "decision_traces"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    selected_option_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


_ROLE_ORDER = {"port": 0, "carrier": 1, "cargo_owner": 2}


class ConsensusRepository:
    def __init__(self, gateway: AppPersistenceGateway) -> None:
        self._gateway = gateway

    async def initialize(self) -> None:
        async with self._gateway.engine.begin() as connection:
            await connection.run_sync(ModuleBase.metadata.create_all)

    async def save_responses(
        self, run_id: str, responses: tuple[NegotiationResponse, ...]
    ) -> tuple[NegotiationResponse, ...]:
        ordered = tuple(sorted(responses, key=lambda item: _ROLE_ORDER[item.agent_role]))
        if not ordered or len({item.candidate_set_id for item in ordered}) != 1:
            raise ValueError("response batch must reference one candidate set")
        candidate_set_id = ordered[0].candidate_set_id

        async def command(session):
            rows = (
                await session.scalars(
                    select(NegotiationResponseRow).where(
                        NegotiationResponseRow.run_id == run_id,
                        NegotiationResponseRow.candidate_set_id == candidate_set_id,
                    )
                )
            ).all()
            if rows:
                existing = tuple(
                    sorted(
                        (NegotiationResponse.model_validate(row.payload_json) for row in rows),
                        key=lambda item: _ROLE_ORDER[item.agent_role],
                    )
                )
                if existing != ordered:
                    raise ValueError("response batch already has different content")
                return existing
            session.add_all(
                NegotiationResponseRow(
                    response_id=item.response_id,
                    run_id=run_id,
                    candidate_set_id=item.candidate_set_id,
                    round_index=item.round_index,
                    agent_role=item.agent_role,
                    payload_json=item.model_dump(mode="json"),
                )
                for item in ordered
            )
            await session.flush()
            return ordered

        return await self._gateway.submit(command)

    async def list_responses(self, run_id: str) -> tuple[NegotiationResponse, ...]:
        async with self._gateway.sessions() as session:
            rows = (
                await session.scalars(
                    select(NegotiationResponseRow).where(NegotiationResponseRow.run_id == run_id)
                )
            ).all()
        return tuple(
            sorted(
                (NegotiationResponse.model_validate(row.payload_json) for row in rows),
                key=lambda item: (item.round_index, _ROLE_ORDER[item.agent_role]),
            )
        )

    async def save_decision(
        self, run_id: str, selected: SelectedOption, trace: DecisionTrace
    ) -> None:
        async def command(session) -> None:
            existing = await session.get(SelectedOptionRow, run_id)
            if existing is not None:
                if existing.payload_json != selected.model_dump(mode="json"):
                    raise ValueError("run already has a different selection")
                stored_trace = await session.get(DecisionTraceRow, run_id)
                if stored_trace is None or stored_trace.payload_json != trace.model_dump(mode="json"):
                    raise ValueError("run already has a different trace")
                return
            session.add(
                SelectedOptionRow(
                    run_id=run_id,
                    candidate_set_id=selected.candidate_set_id,
                    option_id=selected.option_id,
                    payload_json=selected.model_dump(mode="json"),
                )
            )
            session.add(
                DecisionTraceRow(
                    run_id=run_id,
                    selected_option_id=trace.selected_option_id,
                    payload_json=trace.model_dump(mode="json"),
                )
            )
            await session.flush()

        await self._gateway.submit(command)

    async def get_selected(self, run_id: str) -> SelectedOption | None:
        async with self._gateway.sessions() as session:
            row = await session.get(SelectedOptionRow, run_id)
        return SelectedOption.model_validate(row.payload_json) if row else None

    async def get_trace(self, run_id: str) -> DecisionTrace | None:
        async with self._gateway.sessions() as session:
            row = await session.get(DecisionTraceRow, run_id)
        return DecisionTrace.model_validate(row.payload_json) if row else None
