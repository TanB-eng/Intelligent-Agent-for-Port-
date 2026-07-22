import pytest

from app.modules.evaluation import ExactRatio, PreferenceScorer, minimum_ratio

from factories import action, plan, policy, reference, snapshot


@pytest.mark.parametrize(
    ("action_type", "parameters"),
    [
        ("set_vessel_priority", {"ordered_vessel_ids": ("v1", "v2")}),
        ("set_berth_preference", {"vessel_id": "v1", "ordered_berth_ids": ("b1", "b2")}),
        ("request_crane_count", {"vessel_id": "v1", "crane_count": 2}),
        ("set_cargo_order", {"vessel_id": "v1", "ordered_batch_ids": ("c1", "c2")}),
        ("request_start_window", {"vessel_id": "v1", "earliest_minute": 10, "latest_minute": 20}),
        ("accept_delay", {"vessel_id": "v1", "max_delay_minutes": 5}),
        ("protect_cargo_batch", {"cargo_batch_id": "c1"}),
    ],
)
def test_golden_each_action_is_retained(action_type, parameters):
    scorer = PreferenceScorer()
    values = scorer.score(snapshot(), reference({"port": [action("target", action_type, parameters)]}), policy(), plan())
    assert values.by_role["port"] == ExactRatio(numerator=1, denominator=1)


@pytest.mark.parametrize(
    ("action_type", "parameters"),
    [
        ("set_vessel_priority", {"ordered_vessel_ids": ("v1", "v2")}),
        ("set_berth_preference", {"vessel_id": "v1", "ordered_berth_ids": ("b1", "b2")}),
        ("request_crane_count", {"vessel_id": "v1", "crane_count": 2}),
        ("set_cargo_order", {"vessel_id": "v1", "ordered_batch_ids": ("c1", "c2")}),
        ("request_start_window", {"vessel_id": "v1", "earliest_minute": 10, "latest_minute": 20}),
        ("accept_delay", {"vessel_id": "v1", "max_delay_minutes": 5}),
        ("protect_cargo_batch", {"cargo_batch_id": "c1"}),
    ],
)
@pytest.mark.parametrize("disposition", ["conceded", "fallback_covered"])
def test_golden_conceded_or_fallback_covered_action_is_not_retained(action_type, parameters, disposition):
    scorer = PreferenceScorer()
    kwargs = {f"{disposition}_action_ids": ("target",)}
    values = scorer.score(
        snapshot(), reference({"port": [action("target", action_type, parameters)]}),
        policy(), plan(), **kwargs,
    )
    assert values.by_role["port"] == ExactRatio(numerator=0, denominator=1)
    assert values.applied_concession_count == (1 if disposition == "conceded" else 0)
    assert values.fallback_covered_count == (1 if disposition == "fallback_covered" else 0)


@pytest.mark.parametrize(
    ("action_type", "parameters", "policy_update", "plan_kwargs"),
    [
        ("set_vessel_priority", {"ordered_vessel_ids": ("v2", "v1")}, {}, {}),
        ("set_berth_preference", {"vessel_id": "v1", "ordered_berth_ids": ("b2", "b1")}, {}, {}),
        ("request_crane_count", {"vessel_id": "v1", "crane_count": 1}, {}, {}),
        ("set_cargo_order", {"vessel_id": "v1", "ordered_batch_ids": ("c2", "c1")}, {}, {}),
        ("request_start_window", {"vessel_id": "v1", "earliest_minute": 10, "latest_minute": 19}, {}, {"start_minute": 20}),
        ("accept_delay", {"vessel_id": "v1", "max_delay_minutes": 4}, {}, {}),
        ("protect_cargo_batch", {"cargo_batch_id": "c1"}, {}, {"met_deadline": False}),
    ],
)
def test_golden_relaxed_or_changed_action_is_not_retained(action_type, parameters, policy_update, plan_kwargs):
    values = PreferenceScorer().score(
        snapshot(), reference({"port": [action("target", action_type, parameters)]}),
        policy(**policy_update), plan(**plan_kwargs),
    )
    assert values.by_role["port"] == ExactRatio(numerator=0, denominator=1)


@pytest.mark.parametrize("start", [10, 20])
def test_start_window_includes_equality_boundaries(start):
    values = PreferenceScorer().score(
        snapshot(), reference({"port": [action("window", "request_start_window", {"vessel_id": "v1", "earliest_minute": 10, "latest_minute": 20})]}),
        policy(), plan(start_minute=start),
    )
    assert values.by_role["port"].numerator == 1


def test_deadline_and_delay_equality_are_retained():
    values = PreferenceScorer().score(snapshot(), reference({"port": [
        action("delay", "accept_delay", {"vessel_id": "v1", "max_delay_minutes": 5}),
        action("deadline", "protect_cargo_batch", {"cargo_batch_id": "c1"}),
    ]}), policy(), plan(met_deadline=True))
    assert values.by_role["port"] == ExactRatio(numerator=2, denominator=2)


def test_empty_actions_are_na_and_minimum_excludes_them():
    ref = reference({})
    ref = ref.model_copy(update={"proposals_by_role": {role: proposal.model_copy(update={"actions": ()}) for role, proposal in ref.proposals_by_role.items()}})
    values = PreferenceScorer().score(snapshot(), ref, policy(), plan())
    assert values.by_role == {"port": None, "carrier": None, "cargo_owner": None}
    assert values.minimum is None


def test_ratio_minimum_uses_cross_multiplication_without_float():
    assert minimum_ratio((ExactRatio(numerator=2, denominator=3), ExactRatio(numerator=3, denominator=5))) == ExactRatio(numerator=3, denominator=5)


def test_accept_delay_scores_actual_fcfs_plan_when_policy_has_no_delay_limit():
    values = PreferenceScorer().score(
        snapshot(original_end_minute=25),
        reference({"carrier": [action("delay", "accept_delay", {"vessel_id": "v1", "max_delay_minutes": 5})]}),
        policy(accepted_delay_minutes={"v1": None, "v2": None}),
        plan(start_minute=20),
    )
    assert values.by_role["carrier"] == ExactRatio(numerator=1, denominator=1)
