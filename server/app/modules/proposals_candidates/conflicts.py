from itertools import combinations

from app.modules.scenario_data import ScenarioSnapshot, canonical_json_sha256

from .models import Conflict, ReferencePreferenceSet


class ConflictDetector:
    def detect(
        self,
        snapshot: ScenarioSnapshot,
        reference: ReferencePreferenceSet,
    ) -> tuple[Conflict, ...]:
        actions = [
            action
            for proposal in reference.proposals_by_role.values()
            for action in proposal.actions
        ]
        vessels = {item.vessel_id: item for item in snapshot.vessels}
        start_windows = {
            action.parameters.vessel_id: action
            for action in actions
            if action.action_type == "request_start_window"
        }
        windows = {
            vessel_id: (
                (
                    start_windows[vessel_id].parameters.earliest_minute,
                    start_windows[vessel_id].parameters.latest_minute,
                )
                if vessel_id in start_windows
                else (
                    vessel.desired_recovery_window.start_minute,
                    vessel.desired_recovery_window.end_minute,
                )
            )
            for vessel_id, vessel in vessels.items()
        }
        found: list[Conflict] = []

        berth_actions = [
            action for action in actions if action.action_type == "set_berth_preference"
        ]
        for left, right in combinations(berth_actions, 2):
            if (
                left.parameters.ordered_berth_ids[0]
                != right.parameters.ordered_berth_ids[0]
            ):
                continue
            interval = _intersection(
                windows[left.parameters.vessel_id],
                windows[right.parameters.vessel_id],
            )
            if interval:
                found.append(
                    _conflict(
                        "berth",
                        ("port",),
                        (left.action_id, right.action_id),
                        (left.parameters.ordered_berth_ids[0],),
                        interval,
                        "重叠恢复窗口内存在相同首选泊位",
                    )
                )

        crane_actions = [
            action for action in actions if action.action_type == "request_crane_count"
        ]
        for left, right in combinations(crane_actions, 2):
            interval = _intersection(
                windows[left.parameters.vessel_id],
                windows[right.parameters.vessel_id],
            )
            if interval and (
                left.parameters.crane_count + right.parameters.crane_count
                > _capacity_at(snapshot, interval[0])
            ):
                found.append(
                    _conflict(
                        "crane",
                        ("port",),
                        (left.action_id, right.action_id),
                        ("cranes",),
                        interval,
                        "重叠恢复窗口内岸桥软需求超过容量",
                    )
                )

        reopen = snapshot.overrides.closure_minutes or 0
        for action in start_windows.values():
            if action.parameters.latest_minute < reopen:
                found.append(
                    _conflict(
                        "time_window",
                        ("carrier",),
                        (action.action_id,),
                        (action.parameters.vessel_id,),
                        (
                            action.parameters.earliest_minute,
                            action.parameters.latest_minute + 1,
                        ),
                        "请求开始窗口早于港口重开时刻",
                    )
                )

        protected = {
            action.parameters.cargo_batch_id: action
            for action in actions
            if action.action_type == "protect_cargo_batch"
        }
        for action in actions:
            if action.action_type != "set_cargo_order":
                continue
            for batch_id, protection in protected.items():
                if batch_id in action.parameters.ordered_batch_ids and (
                    action.parameters.ordered_batch_ids[0] != batch_id
                ):
                    found.append(
                        _conflict(
                            "preference",
                            ("cargo_owner",),
                            (protection.action_id, action.action_id),
                            (batch_id, action.parameters.vessel_id),
                            None,
                            "受保护批次未处于货物优先顺序首位",
                        )
                    )

        keyed = {item.conflict_id: item for item in found}
        return tuple(keyed[key] for key in sorted(keyed))


def _intersection(
    left: tuple[int, int], right: tuple[int, int]
) -> tuple[int, int] | None:
    start = max(left[0], right[0])
    end = min(left[1], right[1])
    return (start, end) if start < end else None


def _capacity_at(snapshot: ScenarioSnapshot, minute: int) -> int:
    for interval in snapshot.crane_capacity_calendar:
        if interval.start_minute <= minute < interval.end_minute:
            return interval.capacity
    return 0


def _conflict(
    conflict_type,
    roles,
    action_ids,
    resource_ids,
    interval,
    description,
) -> Conflict:
    identity = {
        "type": conflict_type,
        "actions": sorted(action_ids),
        "resources": sorted(resource_ids),
        "interval": interval,
    }
    conflict_id = f"conflict-{canonical_json_sha256(identity)[:16]}"
    return Conflict(
        conflict_id=conflict_id,
        conflict_type=conflict_type,
        participant_roles=roles,
        action_ids=action_ids,
        resource_ids=resource_ids,
        start_minute=None if interval is None else interval[0],
        end_minute=None if interval is None else interval[1],
        description=description,
    )
