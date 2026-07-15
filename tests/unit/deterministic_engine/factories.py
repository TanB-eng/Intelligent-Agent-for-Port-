from app.modules.scenario_data import (
    Berth,
    CargoBatch,
    CostParameters,
    ResourceCapacityInterval,
    ScenarioOverrides,
    ScenarioSnapshot,
    Vessel,
)


SNAPSHOT_HASH = "a" * 64


def vessel(
    vessel_id: str = "vessel-1",
    *,
    eta_minute: int = 480,
    workload_teu: int = 10,
    max_crane_count: int = 4,
    original_berth_id: str = "berth-1",
    original_start_minute: int = 60,
    original_end_minute: int = 120,
) -> Vessel:
    return Vessel(
        vessel_id=vessel_id,
        name=vessel_id,
        eta_minute=eta_minute,
        workload_teu=workload_teu,
        max_crane_count=max_crane_count,
        original_berth_id=original_berth_id,
        original_start_minute=original_start_minute,
        original_end_minute=original_end_minute,
        original_crane_count=min(2, max_crane_count),
        desired_recovery_window={
            "start_minute": eta_minute,
            "end_minute": eta_minute + 240,
        },
        desired_crane_count=min(2, max_crane_count),
    )


def cargo(
    cargo_batch_id: str = "cargo-1",
    *,
    vessel_id: str = "vessel-1",
    teu: int = 10,
    criticality: str = "normal",
    deadline: int | None = None,
    sequence: int = 0,
) -> CargoBatch:
    return CargoBatch(
        cargo_batch_id=cargo_batch_id,
        vessel_id=vessel_id,
        teu=teu,
        criticality=criticality,
        connection_deadline_minute=deadline,
        original_sequence=sequence,
    )


def snapshot(
    *,
    vessels: tuple[Vessel, ...] | None = None,
    cargo_batches: tuple[CargoBatch, ...] | None = None,
    berths: tuple[Berth, ...] | None = None,
    crane_calendar: tuple[ResourceCapacityInterval, ...] | None = None,
    closure_minutes: int = 480,
    crane_capacity: int = 4,
    snapshot_hash: str = SNAPSHOT_HASH,
) -> ScenarioSnapshot:
    resolved_vessels = (vessel(),) if vessels is None else vessels
    resolved_cargo = (cargo(),) if cargo_batches is None else cargo_batches
    horizon_end = closure_minutes + 4320
    default_availability = tuple(
        interval
        for interval in (
            ResourceCapacityInterval(
                start_minute=0,
                end_minute=closure_minutes,
                capacity=0,
            )
            if closure_minutes
            else None,
            ResourceCapacityInterval(
                start_minute=closure_minutes,
                end_minute=horizon_end,
                capacity=1,
            ),
        )
        if interval is not None
    )
    resolved_berths = (
        Berth(
            berth_id="berth-1",
            name="Berth 1",
            compatible_vessel_ids=(),
            availability=default_availability,
        ),
    ) if berths is None else berths
    resolved_crane_calendar = crane_calendar
    if resolved_crane_calendar is None:
        resolved_crane_calendar = tuple(
            interval
            for interval in (
                ResourceCapacityInterval(
                    start_minute=0,
                    end_minute=closure_minutes,
                    capacity=0,
                )
                if closure_minutes
                else None,
                ResourceCapacityInterval(
                    start_minute=closure_minutes,
                    end_minute=horizon_end,
                    capacity=crane_capacity,
                ),
            )
            if interval is not None
        )
    return ScenarioSnapshot(
        scenario_id="scenario-1",
        scenario_version="1.0.0",
        snapshot_schema_version="1.2",
        scenario_start_at="2026-07-15T00:00:00Z",
        planning_horizon_minutes=4320,
        overrides=ScenarioOverrides(
            closure_minutes=closure_minutes,
            closed_berth_ids=(),
            available_crane_count=crane_capacity,
        ),
        berths=resolved_berths,
        crane_capacity_calendar=resolved_crane_calendar,
        vessels=resolved_vessels,
        cargo_batches=resolved_cargo,
        crane_rate_teu_per_hour=20,
        cost_parameters=CostParameters(
            delay_cost_cents_per_minute=100,
            miss_penalty_cents_per_teu=10000,
            berth_change_cost_cents=50000,
        ),
        snapshot_hash=snapshot_hash,
    )
