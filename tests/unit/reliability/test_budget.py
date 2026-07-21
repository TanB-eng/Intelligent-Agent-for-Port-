from fixtures import FakeMonotonicClock


def test_active_elapsed_excludes_paused_wait_and_never_decreases() -> None:
    from app.modules.reliability.budget import ActiveTimeBudget

    clock = FakeMonotonicClock(10)
    budget = ActiveTimeBudget(clock=clock, restored_elapsed_ms=500)
    budget.resume()
    clock.advance(1.25)
    assert budget.elapsed_ms == 1750
    budget.pause()
    clock.advance(100)
    assert budget.elapsed_ms == 1750
    budget.resume()
    clock.advance(0.25)
    assert budget.elapsed_ms == 2000


def test_budget_controller_soft_and_hard_decisions() -> None:
    from app.modules.reliability.budget import BudgetController

    controller = BudgetController()
    assert controller.decide(54_999, has_candidates=True) == "continue"
    assert controller.decide(55_000, has_candidates=True) == "fallback"
    assert controller.decide(55_000, has_candidates=False) == "pause_soft"
    assert controller.decide(85_000, has_candidates=True) == "pause_hard"


def test_budget_fallback_delegates_to_module05_public_ports() -> None:
    from types import SimpleNamespace

    from app.modules.reliability.budget import BudgetController

    selected = object()

    class Fallback:
        def __init__(self):
            self.calls = []

        def select(self, candidate_set, responses, reason):
            self.calls.append((candidate_set, responses, reason))
            return selected

    class Finalizer:
        def __init__(self):
            self.calls = []

        async def finalize_selection(self, run_id, workspace, responses, choice):
            self.calls.append((run_id, workspace, responses, choice))
            return "finalized"

    fallback = Fallback()
    finalizer = Finalizer()
    workspace = SimpleNamespace(candidate_set=SimpleNamespace(options=(object(),)))
    result = __import__("asyncio").run(
        BudgetController(fallback=fallback).finalize_time_budget(
            "run-1", workspace, (), finalizer
        )
    )
    assert result == "finalized"
    assert fallback.calls == [(workspace.candidate_set, (), "time_budget")]
    assert finalizer.calls == [("run-1", workspace, (), selected)]


def test_empty_candidate_set_pauses_without_fallback_call() -> None:
    from types import SimpleNamespace

    import pytest

    from app.modules.reliability.budget import BudgetController

    class Fallback:
        def __init__(self):
            self.calls = 0

        def select(self, *args):
            self.calls += 1

    fallback = Fallback()
    with pytest.raises(ValueError, match="empty"):
        __import__("asyncio").run(
            BudgetController(fallback=fallback).finalize_time_budget(
                "run-1", SimpleNamespace(candidate_set=SimpleNamespace(options=())), (), object()
            )
        )
    assert fallback.calls == 0


def test_hard_budget_fence_ignores_late_responses() -> None:
    from app.modules.reliability.budget import BudgetController, HardBudgetFence

    fence = HardBudgetFence()
    token = fence.begin()
    assert fence.accept(token)
    fence.cancel()
    assert fence.accept(token) is False
    new_token = fence.begin()
    assert fence.accept(new_token)
    without_replay = BudgetController.hard_pause(has_compatible_replay=False)
    with_replay = BudgetController.hard_pause(has_compatible_replay=True)
    assert without_replay.status == "paused"
    assert without_replay.hard_budget_triggered is True
    assert without_replay.replay_available is False
    assert with_replay.replay_available is True
