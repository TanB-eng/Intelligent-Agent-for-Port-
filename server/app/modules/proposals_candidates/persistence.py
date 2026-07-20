from collections.abc import Iterable

from sqlalchemy import ForeignKey, Index, Integer, JSON, String, UniqueConstraint, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.modules.run_api_frontend.service import AppPersistenceGateway

from .models import (
    AgentProposal,
    CandidateEvaluation,
    CandidateSet,
    Conflict,
    ReferencePreferenceSet,
)


class ModuleBase(DeclarativeBase):
    pass


class AgentProposalRow(ModuleBase):
    __tablename__ = "agent_proposals"
    __table_args__ = (
        UniqueConstraint("run_id", "agent_role", name="uq_proposal_run_role"),
    )

    proposal_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    agent_role: Mapped[str] = mapped_column(String(16), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class ConflictRow(ModuleBase):
    __tablename__ = "conflicts"

    conflict_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class CandidateSetRow(ModuleBase):
    __tablename__ = "candidate_sets"
    __table_args__ = (
        UniqueConstraint("run_id", "round_index", name="uq_candidate_set_run_round"),
        Index("ix_candidate_sets_run_round", "run_id", "round_index"),
    )

    candidate_set_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    round_index: Mapped[int] = mapped_column(Integer, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class CandidateEvaluationRow(ModuleBase):
    __tablename__ = "candidate_evaluations"

    candidate_set_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("candidate_sets.candidate_set_id", ondelete="CASCADE"),
        primary_key=True,
    )
    candidate_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class ReferencePreferenceSetRow(ModuleBase):
    __tablename__ = "reference_preference_sets"
    __table_args__ = (
        UniqueConstraint(
            "scenario_id",
            "repeat_index",
            name="uq_reference_scenario_repeat",
        ),
    )

    reference_preference_set_id: Mapped[str] = mapped_column(
        String(64), primary_key=True
    )
    scenario_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    repeat_index: Mapped[int] = mapped_column(Integer, nullable=False)
    preference_set_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class ProposalCandidateRepository:
    def __init__(self, gateway: AppPersistenceGateway) -> None:
        self._gateway = gateway

    async def initialize(self) -> None:
        async with self._gateway.engine.begin() as connection:
            await connection.run_sync(ModuleBase.metadata.create_all)

    async def save_reference_set(self, value: ReferencePreferenceSet) -> None:
        async def command(session) -> None:
            for role in ("port", "carrier", "cargo_owner"):
                proposal = value.proposals_by_role[role]
                session.add(
                    AgentProposalRow(
                        proposal_id=proposal.proposal_id,
                        run_id=proposal.run_id,
                        agent_role=proposal.agent_role,
                        payload_json=proposal.model_dump(mode="json"),
                    )
                )
            session.add(
                ReferencePreferenceSetRow(
                    reference_preference_set_id=value.reference_preference_set_id,
                    scenario_id=value.scenario_id,
                    repeat_index=value.repeat_index,
                    preference_set_hash=value.preference_set_hash,
                    payload_json=value.model_dump(mode="json"),
                )
            )
            await session.flush()

        await self._gateway.submit(command)

    async def get_reference_set(
        self, reference_preference_set_id: str
    ) -> ReferencePreferenceSet | None:
        async with self._gateway.sessions() as session:
            row = await session.get(
                ReferencePreferenceSetRow, reference_preference_set_id
            )
            return (
                ReferencePreferenceSet.model_validate(row.payload_json)
                if row is not None
                else None
            )

    async def publish_candidate_set(
        self,
        *,
        run_id: str,
        conflicts: Iterable[Conflict],
        evaluations: Iterable[CandidateEvaluation],
        candidate_set: CandidateSet,
    ) -> None:
        ordered_conflicts = tuple(sorted(conflicts, key=lambda item: item.conflict_id))
        ordered_evaluations = tuple(
            sorted(evaluations, key=lambda item: item.candidate_id)
        )

        async def command(session) -> None:
            existing = await session.get(
                CandidateSetRow, candidate_set.candidate_set_id
            )
            if existing is not None:
                if (
                    existing.run_id != run_id
                    or existing.round_index != candidate_set.round_index
                    or existing.payload_json != candidate_set.model_dump(mode="json")
                ):
                    raise ValueError("candidate_set_id already has different content")
                return
            for conflict in ordered_conflicts:
                payload = conflict.model_dump(mode="json")
                existing_conflict = await session.get(ConflictRow, conflict.conflict_id)
                if existing_conflict is not None:
                    if (
                        existing_conflict.run_id != run_id
                        or existing_conflict.payload_json != payload
                    ):
                        raise ValueError("conflict_id already has different content")
                    continue
                session.add(
                    ConflictRow(
                        conflict_id=conflict.conflict_id,
                        run_id=run_id,
                        payload_json=payload,
                    )
                )
            session.add(
                CandidateSetRow(
                    candidate_set_id=candidate_set.candidate_set_id,
                    run_id=run_id,
                    round_index=candidate_set.round_index,
                    payload_json=candidate_set.model_dump(mode="json"),
                )
            )
            await session.flush()
            session.add_all(
                CandidateEvaluationRow(
                    candidate_set_id=candidate_set.candidate_set_id,
                    candidate_id=evaluation.candidate_id,
                    payload_json=evaluation.model_dump(mode="json"),
                )
                for evaluation in ordered_evaluations
            )
            await session.flush()

        await self._gateway.submit(command)

    async def get_candidate_set(
        self, run_id: str, round_index: int
    ) -> CandidateSet | None:
        async with self._gateway.sessions() as session:
            row = await session.scalar(
                select(CandidateSetRow).where(
                    CandidateSetRow.run_id == run_id,
                    CandidateSetRow.round_index == round_index,
                )
            )
            return CandidateSet.model_validate(row.payload_json) if row else None

    async def list_proposals(self, run_id: str) -> tuple[AgentProposal, ...]:
        role_order = {"port": 0, "carrier": 1, "cargo_owner": 2}
        async with self._gateway.sessions() as session:
            rows = (
                await session.scalars(
                    select(AgentProposalRow).where(AgentProposalRow.run_id == run_id)
                )
            ).all()
        proposals = tuple(AgentProposal.model_validate(row.payload_json) for row in rows)
        return tuple(sorted(proposals, key=lambda item: role_order[item.agent_role]))

    async def list_conflicts(self, run_id: str) -> tuple[Conflict, ...]:
        async with self._gateway.sessions() as session:
            rows = (
                await session.scalars(
                    select(ConflictRow).where(ConflictRow.run_id == run_id)
                )
            ).all()
        return tuple(
            sorted(
                (Conflict.model_validate(row.payload_json) for row in rows),
                key=lambda item: item.conflict_id,
            )
        )

    async def list_evaluations(
        self, candidate_set_id: str
    ) -> tuple[CandidateEvaluation, ...]:
        async with self._gateway.sessions() as session:
            rows = (
                await session.scalars(
                    select(CandidateEvaluationRow).where(
                        CandidateEvaluationRow.candidate_set_id == candidate_set_id
                    )
                )
            ).all()
        return tuple(
            sorted(
                (CandidateEvaluation.model_validate(row.payload_json) for row in rows),
                key=lambda item: item.candidate_id,
            )
        )
