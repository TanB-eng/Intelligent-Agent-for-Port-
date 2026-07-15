import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal, Mapping

from app.modules.deterministic_engine import (
    Infeasible,
    RecoveryPlan,
    build_fcfs_policy,
    build_schedule,
    simulate,
    validate_plan,
)
from app.modules.scenario_data import ScenarioSnapshot


Intent = Literal["conflict", "no-conflict", "scarcity", "infeasible"]
INTENTS: tuple[Intent, ...] = (
    "conflict",
    "no-conflict",
    "scarcity",
    "infeasible",
)


@dataclass(frozen=True)
class RegressionCase:
    scenario_id: str
    intent: Intent
    minimum_total_vessel_delay_minutes: int | None = None


@dataclass(frozen=True)
class RegressionManifest:
    manifest_version: str
    intent_counts: Mapping[Intent, int]
    scenarios: tuple[RegressionCase, ...]


@dataclass(frozen=True)
class RegressionOutcome:
    scenario_id: str
    intent: Intent
    passed: bool


def _read_payload(source: Path | Mapping[str, object]) -> Mapping[str, object]:
    if isinstance(source, Path):
        payload = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("manifest root must be an object")
        return payload
    return source


def load_manifest(
    source: str | Path | Mapping[str, object],
) -> RegressionManifest:
    payload = _read_payload(Path(source) if isinstance(source, str) else source)
    if payload.get("manifest_version") != "1.0":
        raise ValueError("manifest_version must be 1.0")

    raw_counts = payload.get("intent_counts")
    if not isinstance(raw_counts, dict) or set(raw_counts) != set(INTENTS):
        raise ValueError("intent_counts must contain every closed intent")
    if any(type(value) is not int or value < 0 for value in raw_counts.values()):
        raise ValueError("intent count metadata must be non-negative integers")

    raw_scenarios = payload.get("scenarios")
    if not isinstance(raw_scenarios, list):
        raise ValueError("scenarios must be an array")

    cases: list[RegressionCase] = []
    for raw_case in raw_scenarios:
        if not isinstance(raw_case, dict):
            raise ValueError("scenario entry must be an object")
        scenario_id = raw_case.get("scenario_id")
        intent = raw_case.get("intent")
        if not isinstance(scenario_id, str) or not scenario_id:
            raise ValueError("scenario_id must be a non-empty string")
        if intent not in INTENTS:
            raise ValueError(f"intent is not closed: {intent!r}")
        threshold = raw_case.get("minimum_total_vessel_delay_minutes")
        if intent == "scarcity":
            if type(threshold) is not int or threshold < 1:
                raise ValueError("scarcity requires a positive delay threshold")
        elif threshold is not None:
            raise ValueError("delay threshold is only valid for scarcity")
        cases.append(
            RegressionCase(
                scenario_id=scenario_id,
                intent=intent,
                minimum_total_vessel_delay_minutes=threshold,
            )
        )

    scenario_ids = [case.scenario_id for case in cases]
    if len(scenario_ids) != len(set(scenario_ids)):
        raise ValueError("scenario_id values must be unique")
    actual_counts = Counter(case.intent for case in cases)
    if any(actual_counts[intent] != raw_counts[intent] for intent in INTENTS):
        raise ValueError("intent count metadata does not match scenarios")

    return RegressionManifest(
        manifest_version="1.0",
        intent_counts={intent: raw_counts[intent] for intent in INTENTS},
        scenarios=tuple(sorted(cases, key=lambda case: case.scenario_id)),
    )


def _has_resource_wait(snapshot: ScenarioSnapshot, plan: RecoveryPlan) -> bool:
    vessels = {vessel.vessel_id: vessel for vessel in snapshot.vessels}
    reopen_minute = snapshot.overrides.closure_minutes
    return any(
        assignment.start_minute
        > max(vessels[assignment.vessel_id].eta_minute, reopen_minute)
        for assignment in plan.assignments
    )


def run_manifest(
    source: str | Path | Mapping[str, object],
    snapshot_loader: Callable[[str], ScenarioSnapshot],
) -> tuple[RegressionOutcome, ...]:
    manifest = load_manifest(source)
    outcomes: list[RegressionOutcome] = []
    for case in manifest.scenarios:
        snapshot = snapshot_loader(case.scenario_id)
        policy = build_fcfs_policy(snapshot)
        schedule = build_schedule(snapshot, policy)

        if case.intent == "infeasible":
            passed = isinstance(schedule, Infeasible)
        else:
            passed = isinstance(schedule, RecoveryPlan)
            if passed:
                assert isinstance(schedule, RecoveryPlan)
                passed = validate_plan(snapshot, policy, schedule) == ()
                if case.intent == "conflict":
                    passed = passed and _has_resource_wait(snapshot, schedule)
                elif case.intent == "no-conflict":
                    passed = passed and not _has_resource_wait(snapshot, schedule)
                else:
                    result = simulate(snapshot, schedule)
                    assert result.efficiency_metrics is not None
                    assert case.minimum_total_vessel_delay_minutes is not None
                    passed = passed and (
                        result.efficiency_metrics.total_vessel_delay_minutes
                        >= case.minimum_total_vessel_delay_minutes
                    )

        if not passed:
            raise AssertionError(
                f"{case.scenario_id} did not satisfy intent {case.intent}"
            )
        outcomes.append(
            RegressionOutcome(
                scenario_id=case.scenario_id,
                intent=case.intent,
                passed=True,
            )
        )
    return tuple(outcomes)
