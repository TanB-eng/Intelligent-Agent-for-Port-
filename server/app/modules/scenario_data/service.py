import json
from pathlib import Path

from pydantic import ValidationError

from .calendars import compile_capacity_calendar
from .errors import ScenarioDataError
from .hashing import canonical_json_sha256
from .models import (
    ScenarioDefinition,
    Berth,
    ScenarioOverrides,
    ScenarioSnapshot,
    ScenarioSummary,
)


class ScenarioService:
    def __init__(self, scenario_directory: Path) -> None:
        self._definitions: dict[str, ScenarioDefinition] = {}
        for path in sorted(scenario_directory.glob("*.json")):
            if path.name == "regression-manifest.json":
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                definition = ScenarioDefinition.model_validate(payload)
            except (OSError, json.JSONDecodeError, ValidationError) as error:
                raise ScenarioDataError(
                    "VALIDATION_ERROR",
                    "场景数据校验失败",
                    {"source": path.name, "errors": str(error)},
                ) from error
            if definition.scenario_id in self._definitions:
                raise ScenarioDataError(
                    "VALIDATION_ERROR",
                    "场景 ID 重复",
                    {"source": path.name, "scenario_id": definition.scenario_id},
                )
            self._definitions[definition.scenario_id] = definition

    def list_scenarios(self) -> tuple[ScenarioSummary, ...]:
        return tuple(
            self._definitions[scenario_id].summary()
            for scenario_id in sorted(self._definitions)
        )

    def get_scenario(self, scenario_id: str) -> ScenarioSnapshot:
        definition = self._get_definition(scenario_id)
        return self.freeze_snapshot(
            scenario_id,
            ScenarioOverrides(
                closure_minutes=definition.default_closure_minutes,
                closed_berth_ids=definition.default_closed_berth_ids,
                available_crane_count=definition.default_available_crane_count,
            ),
        )

    def freeze_snapshot(
        self,
        scenario_id: str,
        overrides: ScenarioOverrides,
    ) -> ScenarioSnapshot:
        definition = self._get_definition(scenario_id)
        closure_minutes = (
            definition.default_closure_minutes
            if overrides.closure_minutes is None
            else overrides.closure_minutes
        )
        available_crane_count = (
            definition.default_available_crane_count
            if overrides.available_crane_count is None
            else overrides.available_crane_count
        )
        resolved_overrides = ScenarioOverrides(
            closure_minutes=closure_minutes,
            closed_berth_ids=overrides.closed_berth_ids,
            available_crane_count=available_crane_count,
        )
        if not set(overrides.closed_berth_ids) <= {
            berth.berth_id for berth in definition.berths
        }:
            raise ScenarioDataError(
                "VALIDATION_ERROR",
                "覆盖参数包含未知泊位",
                {"scenario_id": scenario_id},
            )
        max_capacity = max(
            interval.capacity for interval in definition.crane_capacity_calendar
        )
        if (
            available_crane_count is not None
            and available_crane_count > max_capacity
        ):
            raise ScenarioDataError(
                "VALIDATION_ERROR",
                "可用岸桥数超出场景容量",
                {"scenario_id": scenario_id},
            )

        snapshot_end_minute = closure_minutes + definition.planning_horizon_minutes
        compiled_berths = tuple(
            Berth(
                berth_id=berth.berth_id,
                name=berth.name,
                compatible_vessel_ids=berth.compatible_vessel_ids,
                availability=compile_capacity_calendar(
                    berth.availability,
                    horizon=snapshot_end_minute,
                    closure_minutes=closure_minutes,
                    forced_closed=berth.berth_id in overrides.closed_berth_ids,
                ),
            )
            for berth in definition.berths
        )
        compiled_cranes = compile_capacity_calendar(
            definition.crane_capacity_calendar,
            horizon=snapshot_end_minute,
            closure_minutes=closure_minutes,
            capacity_ceiling=available_crane_count,
        )

        payload = {
            "scenario_id": definition.scenario_id,
            "scenario_version": definition.scenario_version,
            "snapshot_schema_version": "1.2",
            "scenario_start_at": definition.scenario_start_at,
            "planning_horizon_minutes": definition.planning_horizon_minutes,
            "overrides": resolved_overrides,
            "berths": compiled_berths,
            "crane_capacity_calendar": compiled_cranes,
            "vessels": definition.vessels,
            "cargo_batches": definition.cargo_batches,
            "crane_rate_teu_per_hour": definition.crane_rate_teu_per_hour,
            "cost_parameters": definition.cost_parameters,
        }
        hash_payload = {
            key: value.model_dump(mode="json")
            if hasattr(value, "model_dump")
            else [item.model_dump(mode="json") for item in value]
            if isinstance(value, tuple)
            else value
            for key, value in payload.items()
            if key != "scenario_start_at"
        }
        digest = canonical_json_sha256(hash_payload)
        return ScenarioSnapshot(**payload, snapshot_hash=digest)

    def _get_definition(self, scenario_id: str) -> ScenarioDefinition:
        try:
            return self._definitions[scenario_id]
        except KeyError as error:
            raise ScenarioDataError(
                "NOT_FOUND",
                "场景不存在",
                {"scenario_id": scenario_id},
            ) from error
