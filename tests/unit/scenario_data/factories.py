from copy import deepcopy
from typing import Any


def scenario_payload(**updates: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "scenario_id": "basic",
        "scenario_version": "1.0.0",
        "name": "Basic scenario",
        "description": "Synthetic scenario for contract tests.",
        "preset_kind": "basic",
        "synthetic_data": True,
        "default_closure_minutes": 0,
        "default_closed_berth_ids": [],
        "default_available_crane_count": 4,
        "scenario_start_at": "2026-07-14T00:00:00Z",
        "planning_horizon_minutes": 4320,
        "berths": [
            {
                "berth_id": "berth-1",
                "name": "Berth 1",
                "compatible_vessel_ids": [],
                "availability": [
                    {"start_minute": 0, "end_minute": 4320, "capacity": 1}
                ],
            }
        ],
        "crane_capacity_calendar": [
            {"start_minute": 0, "end_minute": 4320, "capacity": 4}
        ],
        "vessels": [
            {
                "vessel_id": "vessel-1",
                "name": "Vessel 1",
                "eta_minute": 0,
                "workload_teu": 10,
                "max_crane_count": 4,
                "original_berth_id": "berth-1",
                "original_start_minute": 60,
                "original_end_minute": 120,
                "original_crane_count": 2,
                "desired_recovery_window": {
                    "start_minute": 0,
                    "end_minute": 240,
                },
                "desired_crane_count": 2,
            }
        ],
        "cargo_batches": [
            {
                "cargo_batch_id": "cargo-1",
                "vessel_id": "vessel-1",
                "teu": 10,
                "criticality": "normal",
                "connection_deadline_minute": None,
                "original_sequence": 0,
            }
        ],
        "crane_rate_teu_per_hour": 20,
        "cost_parameters": {
            "delay_cost_cents_per_minute": 100,
            "miss_penalty_cents_per_teu": 10000,
            "berth_change_cost_cents": 50000,
        },
    }
    payload.update(deepcopy(updates))
    return payload

