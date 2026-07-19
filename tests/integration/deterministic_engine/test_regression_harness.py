import json
from collections import Counter

import pytest

from app.modules.scenario_data import ScenarioService

from regression_harness import load_manifest, run_manifest


def manifest(entries):
    counts = {intent: 0 for intent in (
        "conflict",
        "no-conflict",
        "scarcity",
        "infeasible",
    )}
    for entry in entries:
        counts[entry["intent"]] += 1
    return {
        "manifest_version": "1.0",
        "intent_counts": counts,
        "scenarios": entries,
    }


def test_manifest_accepts_mapping_or_path_and_sorts_scenario_ids(
    tmp_path,
    harness_snapshots,
) -> None:
    payload = manifest([
        {"scenario_id": "scenario-z", "intent": "infeasible"},
        {"scenario_id": "scenario-a", "intent": "no-conflict"},
    ])
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert load_manifest(payload) == load_manifest(path)
    outcomes = run_manifest(path, harness_snapshots.__getitem__)

    assert [outcome.scenario_id for outcome in outcomes] == [
        "scenario-a",
        "scenario-z",
    ]


@pytest.mark.parametrize(
    "mutation, message",
    [
        (lambda payload: payload["scenarios"][0].update(intent="unknown"), "intent"),
        (lambda payload: payload["intent_counts"].update(conflict=2), "count"),
        (lambda payload: payload["intent_counts"].pop("scarcity"), "intent_counts"),
    ],
)
def test_manifest_rejects_open_intents_or_incorrect_count_metadata(
    mutation,
    message,
) -> None:
    payload = manifest([
        {"scenario_id": "scenario-a", "intent": "no-conflict"},
    ])
    mutation(payload)

    with pytest.raises(ValueError, match=message):
        load_manifest(payload)


def test_manifest_validates_each_closed_intent(
    harness_snapshots,
) -> None:
    payload = manifest([
        {"scenario_id": "scenario-conflict", "intent": "conflict"},
        {"scenario_id": "scenario-neutral", "intent": "no-conflict"},
        {
            "scenario_id": "scenario-scarcity",
            "intent": "scarcity",
            "minimum_total_vessel_delay_minutes": 15,
        },
        {"scenario_id": "scenario-infeasible", "intent": "infeasible"},
    ])

    outcomes = run_manifest(payload, harness_snapshots.__getitem__)

    assert [outcome.intent for outcome in outcomes] == [
        "conflict",
        "infeasible",
        "no-conflict",
        "scarcity",
    ]
    assert all(outcome.passed for outcome in outcomes)


def test_module_02_does_not_require_or_create_repository_manifest(
    harness_snapshots,
    tmp_path,
) -> None:
    target_directory = tmp_path / "scenarios"
    target_directory.mkdir()

    payload = manifest([
        {"scenario_id": "scenario-neutral", "intent": "no-conflict"},
    ])
    run_manifest(payload, harness_snapshots.__getitem__)

    assert tuple(target_directory.iterdir()) == ()


def test_official_manifest_validates_all_real_scenario_intents(
    repository_manifest_path,
) -> None:
    if not repository_manifest_path.exists():
        pytest.skip("pending module-01-scenario-enrichment")

    official_manifest = load_manifest(repository_manifest_path)
    service = ScenarioService(repository_manifest_path.parent)
    outcomes = run_manifest(repository_manifest_path, service.get_scenario)

    assert len(outcomes) == len(official_manifest.scenarios)
    assert Counter(outcome.intent for outcome in outcomes) == Counter(
        case.intent for case in official_manifest.scenarios
    )
    assert {outcome.intent for outcome in outcomes} == {
        "conflict",
        "no-conflict",
        "scarcity",
        "infeasible",
    }
    assert all(outcome.passed for outcome in outcomes)
