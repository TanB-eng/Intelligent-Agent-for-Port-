import sys
from pathlib import Path

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "server"))

from app.modules.scenario_data import (  # noqa: E402
    Berth,
    CargoBatch,
    CostParameters,
    ResourceCapacityInterval,
    ScenarioOverrides,
    ScenarioSnapshot,
    Vessel,
)


def _snapshot(
    scenario_id: str,
    *,
    vessel_count: int = 1,
    crane_capacity: int = 2,
    original_end_minute: int = 600,
) -> ScenarioSnapshot:
    vessels = tuple(
        Vessel(
            vessel_id=f"vessel-{index}",
            name=f"Vessel {index}",
            eta_minute=480,
            workload_teu=10,
            max_crane_count=2,
            original_berth_id="berth-1",
            original_start_minute=420,
            original_end_minute=original_end_minute,
            original_crane_count=2,
            desired_recovery_window={"start_minute": 480, "end_minute": 720},
            desired_crane_count=2,
        )
        for index in range(1, vessel_count + 1)
    )
    cargo_batches = tuple(
        CargoBatch(
            cargo_batch_id=f"cargo-{index}",
            vessel_id=f"vessel-{index}",
            teu=10,
            criticality="normal",
            connection_deadline_minute=None,
            original_sequence=0,
        )
        for index in range(1, vessel_count + 1)
    )
    return ScenarioSnapshot(
        scenario_id=scenario_id,
        scenario_version="1.0.0",
        snapshot_schema_version="1.2",
        scenario_start_at="2026-07-15T00:00:00Z",
        planning_horizon_minutes=4320,
        overrides=ScenarioOverrides(
            closure_minutes=480,
            closed_berth_ids=(),
            available_crane_count=crane_capacity,
        ),
        berths=(
            Berth(
                berth_id="berth-1",
                name="Berth 1",
                compatible_vessel_ids=(),
                availability=(
                    ResourceCapacityInterval(
                        start_minute=0,
                        end_minute=480,
                        capacity=0,
                    ),
                    ResourceCapacityInterval(
                        start_minute=480,
                        end_minute=4800,
                        capacity=1,
                    ),
                ),
            ),
        ),
        crane_capacity_calendar=(
            ResourceCapacityInterval(
                start_minute=0,
                end_minute=480,
                capacity=0,
            ),
            ResourceCapacityInterval(
                start_minute=480,
                end_minute=4800,
                capacity=crane_capacity,
            ),
        ),
        vessels=vessels,
        cargo_batches=cargo_batches,
        crane_rate_teu_per_hour=20,
        cost_parameters=CostParameters(
            delay_cost_cents_per_minute=100,
            miss_penalty_cents_per_teu=10000,
            berth_change_cost_cents=50000,
        ),
        snapshot_hash=format(sum(map(ord, scenario_id)) % 16, "x") * 64,
    )


@pytest.fixture
def harness_snapshots():
    return {
        "scenario-a": _snapshot("scenario-a"),
        "scenario-z": _snapshot("scenario-z", crane_capacity=1),
        "scenario-conflict": _snapshot("scenario-conflict", vessel_count=2),
        "scenario-neutral": _snapshot("scenario-neutral"),
        "scenario-scarcity": _snapshot(
            "scenario-scarcity",
            vessel_count=2,
            original_end_minute=480,
        ),
        "scenario-infeasible": _snapshot(
            "scenario-infeasible",
            crane_capacity=1,
        ),
    }


@pytest.fixture
def repository_manifest_path() -> Path:
    return (
        Path(__file__).resolve().parents[3]
        / "server"
        / "data"
        / "scenarios"
        / "regression-manifest.json"
    )
