import asyncio
import pytest
from types import SimpleNamespace

from app.modules.evaluation import SingleAgentArm, SingleAgentArmError

from factories import option, reference, workspace


class ScriptedSelector:
    def __init__(self, scripts):
        self.scripts = list(scripts)
        self.calls = []

    async def select(self, workspace, reference, *, repair_errors=()):
        self.calls.append((workspace, reference, tuple(repair_errors)))
        value = self.scripts.pop(0)
        if isinstance(value, Exception):
            raise value
        return value


class RecordingEvaluator:
    def __init__(self, failure_role=None):
        self.calls = []
        self.failure_role = failure_role

    async def evaluate(self, role, selected_option, reference):
        self.calls.append((role, selected_option.option_id, reference.reference_preference_set_id))
        if role == self.failure_role:
            raise RuntimeError("evaluator failed")
        return {"accepted": True, "rationale": f"{role} review"}


class Verifier:
    def __init__(self, passes=True):
        self.passes = passes
        self.calls = []

    def verify(self, snapshot, selected_option):
        self.calls.append((snapshot, selected_option.option_id))
        return self.passes


def test_valid_selection_replays_once_and_three_evaluations_cannot_change_option():
    selected = option()
    source_workspace = workspace(selected)
    source_reference = reference({})
    selector, evaluator, verifier = ScriptedSelector([{"option_id": selected.option_id}]), RecordingEvaluator(), Verifier()
    result = asyncio.run(SingleAgentArm(selector, evaluator, verifier=verifier).run(object(), source_workspace, source_reference))
    assert result.selected_option == selected
    assert [item.agent_role for item in result.role_evaluations] == ["port", "carrier", "cargo_owner"]
    assert selector.calls[0][0] is source_workspace
    assert selector.calls[0][1] is source_reference
    assert all(call[2] == source_reference.reference_preference_set_id for call in evaluator.calls)
    assert len(verifier.calls) == 1


def test_invalid_option_gets_one_targeted_repair():
    selected = option()
    selector = ScriptedSelector([{"option_id": "unknown"}, {"option_id": selected.option_id}])
    asyncio.run(SingleAgentArm(selector, RecordingEvaluator(), verifier=Verifier()).run(object(), workspace(selected), reference({})))
    assert len(selector.calls) == 2
    assert selector.calls[1][2]


@pytest.mark.parametrize("scripts", [([{"option_id": "unknown"}, {"option_id": "still-unknown"}]), ([{}, {}])])
def test_invalid_after_repair_fails_without_fallback(scripts):
    with pytest.raises(SingleAgentArmError, match="invalid selection"):
        asyncio.run(SingleAgentArm(ScriptedSelector(scripts), RecordingEvaluator(), verifier=Verifier()).run(object(), workspace(option()), reference({})))


def test_empty_candidates_fail_before_model_call():
    selector = ScriptedSelector([])
    with pytest.raises(SingleAgentArmError, match="empty candidate"):
        asyncio.run(SingleAgentArm(selector, RecordingEvaluator(), verifier=Verifier()).run(object(), workspace(), reference({})))
    assert selector.calls == []


def test_replay_failure_stops_evaluators():
    evaluator = RecordingEvaluator()
    with pytest.raises(SingleAgentArmError, match="replay"):
        asyncio.run(SingleAgentArm(ScriptedSelector([{"option_id": "option-1"}]), evaluator, verifier=Verifier(False)).run(object(), workspace(option()), reference({})))
    assert evaluator.calls == []


def test_infeasible_replay_fails_without_role_evaluation():
    evaluator = RecordingEvaluator()
    verifier = Verifier(SimpleNamespace(all_match=True, result=SimpleNamespace(feasible=False)))
    with pytest.raises(SingleAgentArmError, match="infeasible"):
        asyncio.run(SingleAgentArm(ScriptedSelector([{"option_id": "option-1"}]), evaluator, verifier=verifier).run(object(), workspace(option()), reference({})))
    assert evaluator.calls == []


def test_evaluator_partial_failure_fails_required_observation():
    with pytest.raises(SingleAgentArmError, match="role evaluation"):
        asyncio.run(SingleAgentArm(ScriptedSelector([{"option_id": "option-1"}]), RecordingEvaluator("carrier"), verifier=Verifier()).run(object(), workspace(option()), reference({})))


def test_single_agent_has_no_coordination_dependencies():
    import inspect
    signature = inspect.signature(SingleAgentArm)
    assert not ({"consensus", "coordinator", "concession", "fallback"} & set(signature.parameters))
