SNAPSHOT_HASH = (
    "e9a27147ad8d45a883dd16a57862fcf341ce1bb5bcb402060ae4e0730aef411f"
)
POLICY_HASH = (
    "d9ff3ffc58060f42b500e577e5a7af595e9c04240ef08c36850e7afbe510e584"
)
PLAN_HASH = (
    "07d3d28449a754fc730984aeac049be7bb2a6c1b33365e65db6c870850f24f89"
)
METRICS_HASH = (
    "a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8"
)

EXPECTED_POLICY_PAYLOAD = {
    "policy_schema_version": "1.0",
    "vessel_priority_order": ["vessel-c1", "vessel-c2", "vessel-c3"],
    "berth_preferences": {
        "vessel-c1": [],
        "vessel-c2": [],
        "vessel-c3": [],
    },
    "requested_crane_counts": {
        "vessel-c1": 2,
        "vessel-c2": 2,
        "vessel-c3": 2,
    },
    "start_windows": {
        "vessel-c1": {"earliest_minute": 420, "latest_minute": 4800},
        "vessel-c2": {"earliest_minute": 450, "latest_minute": 4800},
        "vessel-c3": {"earliest_minute": 480, "latest_minute": 4800},
    },
    "accepted_delay_minutes": {
        "vessel-c1": None,
        "vessel-c2": None,
        "vessel-c3": None,
    },
    "protected_cargo_batch_ids": [],
    "cargo_orders": {
        "vessel-c1": ["cargo-c1-medical", "cargo-c1-normal"],
        "vessel-c2": ["cargo-c2-cold", "cargo-c2-normal"],
        "vessel-c3": ["cargo-c3-normal-a", "cargo-c3-normal-b"],
    },
    "source_action_ids": [],
    "snapshot_hash": SNAPSHOT_HASH,
    "engine_version": "engine-1",
}

EXPECTED_POLICY = {
    **EXPECTED_POLICY_PAYLOAD,
    "policy_hash": POLICY_HASH,
}

EXPECTED_PLAN_PAYLOAD = {
    "assignments": [
        {
            "vessel_id": "vessel-c1",
            "berth_id": "berth-c1",
            "start_minute": 480,
            "end_minute": 510,
            "crane_count": 2,
        },
        {
            "vessel_id": "vessel-c2",
            "berth_id": "berth-c2",
            "start_minute": 480,
            "end_minute": 510,
            "crane_count": 2,
        },
        {
            "vessel_id": "vessel-c3",
            "berth_id": "berth-c1",
            "start_minute": 510,
            "end_minute": 540,
            "crane_count": 2,
        },
    ],
    "cargo_completions": [
        {
            "cargo_batch_id": "cargo-c1-medical",
            "vessel_id": "vessel-c1",
            "sequence": 0,
            "completion_minute": 495,
            "met_connection_deadline": True,
        },
        {
            "cargo_batch_id": "cargo-c1-normal",
            "vessel_id": "vessel-c1",
            "sequence": 1,
            "completion_minute": 510,
            "met_connection_deadline": None,
        },
        {
            "cargo_batch_id": "cargo-c2-cold",
            "vessel_id": "vessel-c2",
            "sequence": 0,
            "completion_minute": 495,
            "met_connection_deadline": True,
        },
        {
            "cargo_batch_id": "cargo-c2-normal",
            "vessel_id": "vessel-c2",
            "sequence": 1,
            "completion_minute": 510,
            "met_connection_deadline": None,
        },
        {
            "cargo_batch_id": "cargo-c3-normal-a",
            "vessel_id": "vessel-c3",
            "sequence": 0,
            "completion_minute": 525,
            "met_connection_deadline": None,
        },
        {
            "cargo_batch_id": "cargo-c3-normal-b",
            "vessel_id": "vessel-c3",
            "sequence": 1,
            "completion_minute": 540,
            "met_connection_deadline": None,
        },
    ],
    "snapshot_hash": SNAPSHOT_HASH,
    "policy_hash": POLICY_HASH,
    "engine_version": "engine-1",
}

EXPECTED_PLAN = {
    **EXPECTED_PLAN_PAYLOAD,
    "plan_hash": PLAN_HASH,
}

EXPECTED_EFFICIENCY_METRICS = {
    "urgent_ontime_teu": 14,
    "urgent_total_teu": 14,
    "urgent_missed_teu": 0,
    "total_vessel_delay_minutes": 810,
    "max_vessel_delay_minutes": 330,
    "recovery_minutes": 60,
    "simulated_loss_cents": 97_200,
    "changed_berth_count": 0,
}

EXPECTED_METRICS_PAYLOAD = {
    "efficiency_metrics": EXPECTED_EFFICIENCY_METRICS,
    "plan_hash": PLAN_HASH,
    "metrics_version": "metrics-1",
}
