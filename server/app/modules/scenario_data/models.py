from datetime import datetime, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from pydantic import field_validator, model_validator


EntityId = Annotated[
    StrictStr,
    Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"),
]
Minute = Annotated[StrictInt, Field(ge=0)]
PositiveInt = Annotated[StrictInt, Field(ge=1)]
MoneyCents = Annotated[StrictInt, Field(ge=0)]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ResourceCapacityInterval(FrozenModel):
    start_minute: Minute
    end_minute: Minute
    capacity: Annotated[StrictInt, Field(ge=0)]

    @model_validator(mode="after")
    def validate_interval(self) -> "ResourceCapacityInterval":
        if self.start_minute >= self.end_minute:
            raise ValueError("start_minute must be less than end_minute")
        return self


class DesiredRecoveryWindow(FrozenModel):
    start_minute: Minute
    end_minute: Minute

    @model_validator(mode="after")
    def validate_interval(self) -> "DesiredRecoveryWindow":
        if self.start_minute >= self.end_minute:
            raise ValueError("start_minute must be less than end_minute")
        return self


class Berth(FrozenModel):
    berth_id: EntityId
    name: Annotated[StrictStr, Field(min_length=1)]
    compatible_vessel_ids: tuple[EntityId, ...]
    availability: tuple[ResourceCapacityInterval, ...]

    @field_validator("compatible_vessel_ids", mode="before")
    @classmethod
    def normalize_compatible_vessels(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value

    @model_validator(mode="after")
    def validate_availability(self) -> "Berth":
        if any(interval.capacity not in (0, 1) for interval in self.availability):
            raise ValueError("availability capacity must be 0 or 1")
        return self


class Vessel(FrozenModel):
    vessel_id: EntityId
    name: Annotated[StrictStr, Field(min_length=1)]
    eta_minute: Minute
    workload_teu: PositiveInt
    max_crane_count: PositiveInt
    original_berth_id: EntityId
    original_start_minute: Minute
    original_end_minute: Minute
    original_crane_count: PositiveInt
    desired_recovery_window: DesiredRecoveryWindow
    desired_crane_count: PositiveInt

    @model_validator(mode="after")
    def validate_original_plan(self) -> "Vessel":
        if self.original_end_minute <= self.original_start_minute:
            raise ValueError("original_end_minute must be after original_start_minute")
        if self.original_crane_count > self.max_crane_count:
            raise ValueError("original_crane_count exceeds max_crane_count")
        if self.desired_crane_count > self.max_crane_count:
            raise ValueError("desired_crane_count exceeds max_crane_count")
        return self


class CargoBatch(FrozenModel):
    cargo_batch_id: EntityId
    vessel_id: EntityId
    teu: PositiveInt
    criticality: Literal["emergency", "cold_chain", "normal"]
    connection_deadline_minute: Minute | None
    original_sequence: Minute

    @model_validator(mode="after")
    def validate_deadline(self) -> "CargoBatch":
        if self.criticality in ("emergency", "cold_chain"):
            if self.connection_deadline_minute is None:
                raise ValueError(
                    "connection_deadline_minute is required for urgent cargo"
                )
        return self


class CostParameters(FrozenModel):
    delay_cost_cents_per_minute: MoneyCents
    miss_penalty_cents_per_teu: MoneyCents
    berth_change_cost_cents: MoneyCents


class ScenarioOverrides(FrozenModel):
    closure_minutes: Annotated[StrictInt, Field(ge=0, le=1440)] | None
    closed_berth_ids: tuple[EntityId, ...]
    available_crane_count: PositiveInt | None

    @field_validator("closed_berth_ids", mode="before")
    @classmethod
    def normalize_closed_berths(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value


class ScenarioSummary(FrozenModel):
    scenario_id: EntityId
    scenario_version: StrictStr
    name: Annotated[StrictStr, Field(min_length=1, max_length=80)]
    description: Annotated[StrictStr, Field(min_length=1, max_length=300)]
    preset_kind: Literal["basic", "competition", "pressure", "regression"]
    synthetic_data: StrictBool
    default_closure_minutes: Annotated[StrictInt, Field(ge=0, le=1440)]
    berth_count: PositiveInt
    crane_capacity: PositiveInt


def validate_complete_calendar(
    calendar: tuple[ResourceCapacityInterval, ...],
    horizon: int,
    field_name: str,
) -> None:
    if not calendar or calendar[0].start_minute != 0:
        raise ValueError(f"{field_name} must start at 0")
    if calendar[-1].end_minute != horizon:
        raise ValueError(f"{field_name} must end at planning horizon")
    for current, following in zip(calendar, calendar[1:], strict=False):
        if current.end_minute != following.start_minute:
            raise ValueError(f"{field_name} must be contiguous and non-overlapping")


class ScenarioDefinition(FrozenModel):
    scenario_id: EntityId
    scenario_version: StrictStr
    name: Annotated[StrictStr, Field(min_length=1, max_length=80)]
    description: Annotated[StrictStr, Field(min_length=1, max_length=300)]
    preset_kind: Literal["basic", "competition", "pressure", "regression"]
    synthetic_data: StrictBool
    default_closure_minutes: Annotated[StrictInt, Field(ge=0, le=1440)]
    default_closed_berth_ids: tuple[EntityId, ...]
    default_available_crane_count: PositiveInt
    scenario_start_at: StrictStr
    planning_horizon_minutes: Annotated[StrictInt, Field(ge=0)]
    berths: tuple[Berth, ...]
    crane_capacity_calendar: tuple[ResourceCapacityInterval, ...]
    vessels: tuple[Vessel, ...]
    cargo_batches: tuple[CargoBatch, ...]
    crane_rate_teu_per_hour: PositiveInt
    cost_parameters: CostParameters

    @field_validator("scenario_start_at")
    @classmethod
    def validate_scenario_start_at(cls, value: str) -> str:
        if "T" not in value or not value.endswith("Z"):
            raise ValueError("scenario_start_at must be RFC 3339 UTC")
        try:
            parsed = datetime.fromisoformat(value[:-1] + "+00:00")
        except ValueError as error:
            raise ValueError("scenario_start_at must be RFC 3339 UTC") from error
        if parsed.utcoffset() != timedelta(0):
            raise ValueError("scenario_start_at must be UTC")
        return value

    @field_validator("default_closed_berth_ids", mode="before")
    @classmethod
    def normalize_default_closed_berths(cls, value: object) -> object:
        if isinstance(value, (list, tuple)):
            return tuple(sorted(set(value)))
        return value

    @field_validator("berths", mode="after")
    @classmethod
    def sort_berths(cls, value: tuple[Berth, ...]) -> tuple[Berth, ...]:
        return tuple(sorted(value, key=lambda berth: berth.berth_id))

    @field_validator("vessels", mode="after")
    @classmethod
    def sort_vessels(cls, value: tuple[Vessel, ...]) -> tuple[Vessel, ...]:
        return tuple(sorted(value, key=lambda vessel: vessel.vessel_id))

    @field_validator("cargo_batches", mode="after")
    @classmethod
    def sort_cargo_batches(
        cls, value: tuple[CargoBatch, ...]
    ) -> tuple[CargoBatch, ...]:
        return tuple(sorted(value, key=lambda cargo: cargo.cargo_batch_id))

    @model_validator(mode="after")
    def validate_definition(self) -> "ScenarioDefinition":
        if self.planning_horizon_minutes != 4320:
            raise ValueError("planning_horizon_minutes must equal 4320")
        validate_complete_calendar(
            self.crane_capacity_calendar,
            self.planning_horizon_minutes,
            "crane_capacity_calendar",
        )
        for berth in self.berths:
            validate_complete_calendar(
                berth.availability,
                self.planning_horizon_minutes,
                f"availability[{berth.berth_id}]",
            )

        berth_ids = [berth.berth_id for berth in self.berths]
        vessel_ids = [vessel.vessel_id for vessel in self.vessels]
        cargo_ids = [cargo.cargo_batch_id for cargo in self.cargo_batches]
        if len(berth_ids) != len(set(berth_ids)):
            raise ValueError("duplicate berth_id")
        if len(vessel_ids) != len(set(vessel_ids)):
            raise ValueError("duplicate vessel_id")
        if len(cargo_ids) != len(set(cargo_ids)):
            raise ValueError("duplicate cargo_batch_id")

        known_vessels = set(vessel_ids)
        known_berths = {berth.berth_id: berth for berth in self.berths}
        if not set(self.default_closed_berth_ids) <= set(known_berths):
            raise ValueError("default_closed_berth_ids contains unknown berth")
        max_capacity = max(interval.capacity for interval in self.crane_capacity_calendar)
        if self.default_available_crane_count > max_capacity:
            raise ValueError("default_available_crane_count exceeds crane capacity")

        cargo_by_vessel: dict[str, list[CargoBatch]] = {
            vessel_id: [] for vessel_id in vessel_ids
        }
        for cargo in self.cargo_batches:
            if cargo.vessel_id not in known_vessels:
                raise ValueError(f"vessel_id {cargo.vessel_id} does not exist")
            cargo_by_vessel[cargo.vessel_id].append(cargo)

        for berth in self.berths:
            if not set(berth.compatible_vessel_ids) <= known_vessels:
                raise ValueError(
                    f"compatible_vessel_ids for {berth.berth_id} contains unknown vessel"
                )
        for vessel in self.vessels:
            berth = known_berths.get(vessel.original_berth_id)
            if berth is None:
                raise ValueError(
                    f"original_berth_id {vessel.original_berth_id} does not exist"
                )
            if (
                berth.compatible_vessel_ids
                and vessel.vessel_id not in berth.compatible_vessel_ids
            ):
                raise ValueError("original_berth_id is not compatible with vessel")
            if vessel.max_crane_count > max_capacity:
                raise ValueError("max_crane_count exceeds scenario crane capacity")
            vessel_cargo = cargo_by_vessel[vessel.vessel_id]
            if sum(cargo.teu for cargo in vessel_cargo) != vessel.workload_teu:
                raise ValueError(f"workload_teu mismatch for {vessel.vessel_id}")
            sequences = sorted(cargo.original_sequence for cargo in vessel_cargo)
            if sequences != list(range(len(vessel_cargo))):
                raise ValueError(f"original_sequence invalid for {vessel.vessel_id}")
        return self

    def summary(self) -> ScenarioSummary:
        return ScenarioSummary(
            scenario_id=self.scenario_id,
            scenario_version=self.scenario_version,
            name=self.name,
            description=self.description,
            preset_kind=self.preset_kind,
            synthetic_data=self.synthetic_data,
            default_closure_minutes=self.default_closure_minutes,
            berth_count=len(self.berths),
            crane_capacity=max(
                interval.capacity for interval in self.crane_capacity_calendar
            ),
        )


class ScenarioSnapshot(FrozenModel):
    scenario_id: EntityId
    scenario_version: StrictStr
    snapshot_schema_version: StrictStr
    scenario_start_at: StrictStr
    planning_horizon_minutes: Annotated[StrictInt, Field(ge=0)]
    overrides: ScenarioOverrides
    berths: tuple[Berth, ...]
    crane_capacity_calendar: tuple[ResourceCapacityInterval, ...]
    vessels: tuple[Vessel, ...]
    cargo_batches: tuple[CargoBatch, ...]
    crane_rate_teu_per_hour: PositiveInt
    cost_parameters: CostParameters
    snapshot_hash: Annotated[StrictStr, Field(pattern=r"^[0-9a-f]{64}$")]
