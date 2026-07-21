from time import monotonic
from typing import Callable, Literal

from pydantic import BaseModel, ConfigDict


class BudgetPauseState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["paused"] = "paused"
    hard_budget_triggered: bool
    degradation_reason: Literal["time_budget"] = "time_budget"
    replay_available: bool


class ActiveTimeBudget:
    def __init__(self, *, clock: Callable[[], float] = monotonic, restored_elapsed_ms: int = 0) -> None:
        self.clock = clock
        self._elapsed_ms = max(0, restored_elapsed_ms)
        self._started_at: float | None = None

    @property
    def elapsed_ms(self) -> int:
        if self._started_at is None:
            return self._elapsed_ms
        return max(self._elapsed_ms, self._elapsed_ms + int((self.clock() - self._started_at) * 1000))

    def resume(self) -> None:
        if self._started_at is None:
            self._started_at = self.clock()

    def pause(self) -> None:
        if self._started_at is not None:
            self._elapsed_ms = self.elapsed_ms
            self._started_at = None


class BudgetController:
    def __init__(self, *, fallback=None) -> None:
        self._fallback = fallback

    def decide(self, elapsed_ms: int, *, has_candidates: bool) -> Literal["continue", "fallback", "pause_soft", "pause_hard"]:
        if elapsed_ms >= 85_000:
            return "pause_hard"
        if elapsed_ms >= 55_000:
            return "fallback" if has_candidates else "pause_soft"
        return "continue"

    async def finalize_time_budget(self, run_id, workspace, responses, finalizer):
        if self._fallback is None:
            raise RuntimeError("Module 05 fallback is required")
        if not workspace.candidate_set.options:
            raise ValueError("cannot fallback on an empty candidate set")
        selected = self._fallback.select(
            workspace.candidate_set, responses, "time_budget"
        )
        return await finalizer.finalize_selection(
            run_id, workspace, responses, selected
        )

    @staticmethod
    def hard_pause(*, has_compatible_replay: bool) -> BudgetPauseState:
        return BudgetPauseState(
            hard_budget_triggered=True,
            replay_available=has_compatible_replay,
        )


class HardBudgetFence:
    def __init__(self) -> None:
        self._generation = 0

    def begin(self) -> int:
        return self._generation

    def cancel(self) -> None:
        self._generation += 1

    def accept(self, token: int) -> bool:
        return token == self._generation
