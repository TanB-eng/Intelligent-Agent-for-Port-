from typing import Any

from app.modules.scenario_data import ScenarioSnapshot

from .models import AgentProposal, ProposalAction


ROLE_ACTIONS = {
    "port": {
        "set_vessel_priority",
        "set_berth_preference",
        "request_crane_count",
    },
    "carrier": {"request_start_window", "accept_delay"},
    "cargo_owner": {"protect_cargo_batch", "set_cargo_order"},
}


class ProposalValidationError(ValueError):
    def __init__(self, message: str, details: dict[str, Any]) -> None:
        super().__init__(message)
        self.code = "VALIDATION_ERROR"
        self.message = message
        self.details = details


class ProposalValidator:
    def validate(
        self, snapshot: ScenarioSnapshot, proposal: AgentProposal
    ) -> AgentProposal:
        if proposal.snapshot_hash != snapshot.snapshot_hash:
            self._fail("snapshot_hash", "proposal snapshot hash is stale")

        vessels = {item.vessel_id: item for item in snapshot.vessels}
        berths = {item.berth_id: item for item in snapshot.berths}
        cargo = {item.cargo_batch_id: item for item in snapshot.cargo_batches}
        known_entities = set(vessels) | set(berths) | set(cargo)

        for action in proposal.actions:
            if action.action_type not in ROLE_ACTIONS[proposal.agent_role]:
                self._fail(action.action_id, "action is not owned by proposal role")
            if not set(action.target_entity_ids) <= known_entities:
                self._fail(action.action_id, "target_entity_ids contains unknown entity")
            expected_targets = self._validate_parameters(
                snapshot, action, vessels, berths, cargo
            )
            if set(action.target_entity_ids) != expected_targets:
                self._fail(action.action_id, "target_entity_ids does not match parameters")
        return proposal

    def _validate_parameters(
        self,
        snapshot: ScenarioSnapshot,
        action: ProposalAction,
        vessels: dict,
        berths: dict,
        cargo: dict,
    ) -> set[str]:
        parameters = action.parameters
        if action.action_type == "set_vessel_priority":
            ordered = parameters.ordered_vessel_ids
            self._require_exact_order_set(action.action_id, ordered, set(vessels))
            return set(ordered)
        if action.action_type == "set_berth_preference":
            self._require_known(action.action_id, parameters.vessel_id, vessels)
            ordered = parameters.ordered_berth_ids
            if len(ordered) != len(set(ordered)) or not set(ordered) <= set(berths):
                self._fail(action.action_id, "ordered_berth_ids is invalid")
            compatible = {
                berth.berth_id
                for berth in snapshot.berths
                if not berth.compatible_vessel_ids
                or parameters.vessel_id in berth.compatible_vessel_ids
            }
            if not set(ordered) <= compatible:
                self._fail(action.action_id, "berth preference is incompatible")
            return {parameters.vessel_id, *ordered}
        if action.action_type == "request_crane_count":
            vessel = self._require_known(action.action_id, parameters.vessel_id, vessels)
            if parameters.crane_count > vessel.max_crane_count:
                self._fail(action.action_id, "crane_count exceeds vessel maximum")
            return {parameters.vessel_id}
        if action.action_type == "request_start_window":
            self._require_known(action.action_id, parameters.vessel_id, vessels)
            horizon = max(
                interval.end_minute for interval in snapshot.crane_capacity_calendar
            )
            if parameters.latest_minute > horizon:
                self._fail(action.action_id, "start window exceeds planning horizon")
            return {parameters.vessel_id}
        if action.action_type == "accept_delay":
            self._require_known(action.action_id, parameters.vessel_id, vessels)
            if parameters.max_delay_minutes > snapshot.planning_horizon_minutes:
                self._fail(action.action_id, "accepted delay exceeds planning horizon")
            return {parameters.vessel_id}
        if action.action_type == "protect_cargo_batch":
            self._require_known(action.action_id, parameters.cargo_batch_id, cargo)
            return {parameters.cargo_batch_id}
        if action.action_type == "set_cargo_order":
            self._require_known(action.action_id, parameters.vessel_id, vessels)
            expected = {
                item.cargo_batch_id
                for item in snapshot.cargo_batches
                if item.vessel_id == parameters.vessel_id
            }
            self._require_exact_order_set(
                action.action_id, parameters.ordered_batch_ids, expected
            )
            return {parameters.vessel_id, *parameters.ordered_batch_ids}
        raise AssertionError("closed proposal action union exhausted")

    def _require_known(self, action_id: str, entity_id: str, mapping: dict):
        value = mapping.get(entity_id)
        if value is None:
            self._fail(action_id, f"unknown entity: {entity_id}")
        return value

    def _require_exact_order_set(
        self, action_id: str, ordered: tuple[str, ...], expected: set[str]
    ) -> None:
        if len(ordered) != len(set(ordered)) or set(ordered) != expected:
            self._fail(action_id, "ordered ids must contain each expected entity once")

    def _fail(self, field: str, reason: str) -> None:
        raise ProposalValidationError(
            "proposal validation failed",
            {"field": field, "reason": reason},
        )
