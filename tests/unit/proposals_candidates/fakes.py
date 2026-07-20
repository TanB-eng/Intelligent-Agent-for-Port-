import asyncio
from collections import defaultdict


ROLES = ("port", "carrier", "cargo_owner")


def proposal_payload(role: str, snapshot, *, invalid: str | None = None) -> dict:
    actions_by_role = {
        "port": [
            {
                "action_id": "action-port-priority",
                "action_type": "set_vessel_priority",
                "target_entity_ids": [v.vessel_id for v in snapshot.vessels],
                "source_refs": ["snapshot.vessels"],
                "rationale": "优先保障高紧迫船舶",
                "parameters": {
                    "ordered_vessel_ids": [v.vessel_id for v in snapshot.vessels]
                },
            },
            {
                "action_id": "action-port-berth",
                "action_type": "set_berth_preference",
                "target_entity_ids": ["vessel-c1", "berth-c1", "berth-c2"],
                "source_refs": ["snapshot.berths"],
                "rationale": "保留可兼容泊位顺序",
                "parameters": {
                    "vessel_id": "vessel-c1",
                    "ordered_berth_ids": ["berth-c1", "berth-c2"],
                },
            },
            {
                "action_id": "action-port-cranes",
                "action_type": "request_crane_count",
                "target_entity_ids": ["vessel-c1"],
                "source_refs": ["snapshot.crane_capacity_calendar"],
                "rationale": "请求三台岸桥缩短作业",
                "parameters": {"vessel_id": "vessel-c1", "crane_count": 3},
            },
            {
                "action_id": "action-port-berth-c2",
                "action_type": "set_berth_preference",
                "target_entity_ids": ["vessel-c2", "berth-c1", "berth-c2"],
                "source_refs": ["snapshot.berths"],
                "rationale": "冷链班轮也优先一号泊位",
                "parameters": {
                    "vessel_id": "vessel-c2",
                    "ordered_berth_ids": ["berth-c1", "berth-c2"],
                },
            },
            {
                "action_id": "action-port-cranes-c2",
                "action_type": "request_crane_count",
                "target_entity_ids": ["vessel-c2"],
                "source_refs": ["snapshot.crane_capacity_calendar"],
                "rationale": "冷链班轮请求两台岸桥",
                "parameters": {"vessel_id": "vessel-c2", "crane_count": 2},
            },
        ],
        "carrier": [
            {
                "action_id": "action-carrier-window",
                "action_type": "request_start_window",
                "target_entity_ids": ["vessel-c1"],
                "source_refs": ["snapshot.vessels"],
                "rationale": "在目标恢复窗口内开始",
                "parameters": {
                    "vessel_id": "vessel-c1",
                    "earliest_minute": 480,
                    "latest_minute": 600,
                },
            },
            {
                "action_id": "action-carrier-delay",
                "action_type": "accept_delay",
                "target_entity_ids": ["vessel-c3"],
                "source_refs": ["snapshot.vessels"],
                "rationale": "综合货运轮可接受九十分钟延误",
                "parameters": {
                    "vessel_id": "vessel-c3",
                    "max_delay_minutes": 90,
                },
            },
        ],
        "cargo_owner": [
            {
                "action_id": "action-cargo-protect",
                "action_type": "protect_cargo_batch",
                "target_entity_ids": ["cargo-c1-medical"],
                "source_refs": ["snapshot.cargo_batches"],
                "rationale": "保护医疗货物衔接时限",
                "parameters": {"cargo_batch_id": "cargo-c1-medical"},
            },
            {
                "action_id": "action-cargo-order",
                "action_type": "set_cargo_order",
                "target_entity_ids": [
                    "vessel-c1",
                    "cargo-c1-medical",
                    "cargo-c1-normal",
                ],
                "source_refs": ["snapshot.cargo_batches"],
                "rationale": "医疗批次优先卸载",
                "parameters": {
                    "vessel_id": "vessel-c1",
                    "ordered_batch_ids": [
                        "cargo-c1-medical",
                        "cargo-c1-normal",
                    ],
                },
            },
        ],
    }
    payload = {
        "proposal_id": f"proposal-{role}",
        "run_id": "run-1",
        "agent_role": role,
        "actions": actions_by_role[role],
        "snapshot_hash": snapshot.snapshot_hash,
        "prompt_version": "proposal-v1",
        "model_version": "fake-v1",
    }
    if invalid == "unauthorized":
        payload["actions"] = actions_by_role["port"][:1]
    elif invalid == "unknown_entity":
        payload["actions"][0]["target_entity_ids"] = ["vessel-unknown"]
    elif invalid == "stale_hash":
        payload["snapshot_hash"] = "f" * 64
    elif invalid == "extra":
        payload["unexpected"] = True
    elif invalid == "bad_order":
        payload["actions"][-1]["parameters"]["ordered_batch_ids"] = [
            "cargo-c1-medical"
        ]
    return payload


class ScriptedProposalModel:
    def __init__(self, scripts: dict[str, list[dict | Exception]]) -> None:
        self.scripts = {role: list(items) for role, items in scripts.items()}
        self.calls = defaultdict(int)
        self.repairs: dict[str, list[tuple[str, ...]]] = defaultdict(list)
        self.active = 0
        self.max_active = 0

    async def propose(self, role, snapshot, *, repair_errors=()):
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        await asyncio.sleep(0)
        self.active -= 1
        index = self.calls[role]
        self.calls[role] += 1
        self.repairs[role].append(tuple(repair_errors))
        item = self.scripts[role][index]
        if isinstance(item, Exception):
            raise item
        return item


class RecordingEventWriter:
    def __init__(self) -> None:
        self.events: list[tuple] = []

    async def append(self, run_id, stage, event_type, summary, payload):
        self.events.append((run_id, stage, event_type, summary, payload))


class RecordingReferenceRepository:
    def __init__(self) -> None:
        self.values = []

    async def save_reference_set(self, value):
        self.values.append(value)


class RecordingCandidateRepository:
    def __init__(self) -> None:
        self.published = []
        self.reference = None

    async def publish_candidate_set(self, **values):
        self.published.append(values)

    async def get_candidate_set(self, run_id, round_index):
        for value in reversed(self.published):
            if value["run_id"] == run_id and value["candidate_set"].round_index == round_index:
                return value["candidate_set"]
        return None

    async def list_proposals(self, run_id):
        if not self.published:
            return ()
        reference = self.published[-1].get("reference")
        return () if reference is None else tuple(reference.proposals_by_role.values())

    async def list_conflicts(self, run_id):
        return () if not self.published else self.published[-1]["conflicts"]

    async def list_evaluations(self, candidate_set_id):
        return () if not self.published else self.published[-1]["evaluations"]

    async def get_reference_set(self, reference_preference_set_id):
        if (
            self.reference is not None
            and self.reference.reference_preference_set_id == reference_preference_set_id
        ):
            return self.reference
        return None
