import asyncio

import pytest

from factories import reference, snapshot, workspace


class RecordingRepository:
    def __init__(self) -> None:
        self.saved = ()
        self.applied = ()
        self.apply_calls = 0

    async def initialize(self):
        return None

    async def save_generated(self, run_id, concessions):
        self.saved = concessions

    async def list_for_run(self, run_id):
        return self.saved

    async def get_applied_action_ids(self, run_id):
        return tuple(item.target_action_id for item in self.applied)

    async def apply_batch(self, run_id, concessions, result):
        self.apply_calls += 1
        self.applied = concessions
        return result


def test_generation_is_stable_bounded_and_never_relaxes_emergency_protection() -> None:
    from app.modules.concessions_fallback import ConcessionService

    async def exercise() -> None:
        repository = RecordingRepository()
        service = ConcessionService(repository)
        first = await service.generate("run-1", workspace(), snapshot())
        second = await service.generate("run-1", workspace(), snapshot())
        assert first == second
        assert tuple(item.patch_type for item in first) == (
            "lower_vessel_priority_one",
            "remove_berth_preference",
            "reduce_crane_one",
            "extend_window_30",
            "lower_non_emergency_cargo_one",
        )
        assert all(item.candidate_set_id == "set-1" for item in first)
        assert "action-cargo-protect" not in {
            item.target_action_id for item in first
        }

    asyncio.run(exercise())


def test_preview_matches_generation_without_persisting() -> None:
    from app.modules.concessions_fallback import ConcessionService

    async def exercise() -> None:
        repository = RecordingRepository()
        service = ConcessionService(repository)
        preview = service.preview("run-1", workspace(), snapshot())
        assert repository.saved == ()
        generated = await service.generate("run-1", workspace(), snapshot())
        assert preview == generated

    asyncio.run(exercise())


def test_validator_rejects_same_action_whole_batch_without_write() -> None:
    from app.modules.concessions_fallback import (
        Concession,
        ConcessionChoice,
        ConcessionService,
    )

    async def exercise() -> None:
        repository = RecordingRepository()
        service = ConcessionService(repository)
        concessions = await service.generate("run-1", workspace(), snapshot())
        original = next(
            item for item in concessions if item.target_action_id == "action-port-crane"
        )
        duplicate = Concession.model_validate(
            {
                **original.model_dump(mode="json"),
                "concession_id": "concession-duplicate",
                "owner_agent": "carrier",
            }
        )
        repository.saved = (*concessions, duplicate)
        result, _ = await service.apply_choices(
            "run-1",
            reference(),
            (
                ConcessionChoice(
                    agent_role="port",
                    round_index=1,
                    candidate_set_id="set-1",
                    selected_concession_id=original.concession_id,
                ),
                ConcessionChoice(
                    agent_role="carrier",
                    round_index=1,
                    candidate_set_id="set-1",
                    selected_concession_id=duplicate.concession_id,
                ),
            ),
        )
        assert result.applied is False
        assert result.error_code == "CONCESSION_BATCH_CONFLICT"
        assert repository.apply_calls == 0

    asyncio.run(exercise())


def test_valid_batch_returns_effective_actions_without_mutating_reference() -> None:
    from app.modules.concessions_fallback import ConcessionChoice, ConcessionService

    async def exercise() -> None:
        repository = RecordingRepository()
        service = ConcessionService(repository)
        concessions = await service.generate("run-1", workspace(), snapshot())
        original = reference()
        before = original.model_dump(mode="json")
        by_type = {item.patch_type: item for item in concessions}
        result, effective = await service.apply_choices(
            "run-1",
            original,
            (
                ConcessionChoice(
                    agent_role="port",
                    round_index=1,
                    candidate_set_id="set-1",
                    selected_concession_id=by_type["reduce_crane_one"].concession_id,
                ),
                ConcessionChoice(
                    agent_role="carrier",
                    round_index=1,
                    candidate_set_id="set-1",
                    selected_concession_id=by_type["extend_window_30"].concession_id,
                ),
            ),
        )
        assert result.applied is True
        assert repository.apply_calls == 1
        assert original.model_dump(mode="json") == before
        crane = next(
            action for action in effective["port"] if action.action_id == "action-port-crane"
        )
        window = next(
            action for action in effective["carrier"] if action.action_id == "action-carrier-window"
        )
        assert crane.parameters.crane_count == 2
        assert window.parameters.latest_minute == 630

    asyncio.run(exercise())


def test_second_round_choice_is_rejected_before_repository_write() -> None:
    from app.modules.concessions_fallback import (
        ConcessionChoice,
        ConcessionDomainError,
        ConcessionService,
    )

    payload = {
        "agent_role": "port",
        "round_index": 1,
        "candidate_set_id": "set-1",
        "selected_concession_id": None,
    }
    choice = ConcessionChoice.model_construct(**{**payload, "round_index": 2})
    repository = RecordingRepository()
    with pytest.raises(ConcessionDomainError) as captured:
        asyncio.run(
            ConcessionService(repository).apply_choices(
                "run-1", reference(), (choice,)
            )
        )
    assert captured.value.code == "SECOND_ROUND_CONCESSION_FORBIDDEN"
    assert repository.apply_calls == 0
