# 场景查询与运行 API 契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 03 — run-api-frontend
Consumers: web, Module 04–10, tests
```

所有错误使用 `platform.md#ApiError`。时间戳为 RFC3339 UTC，业务时间仍使用相对整数分钟。

## 1. GET /api/v1/scenarios

响应 `200`：

| 字段 | 类型 | 说明 |
|---|---|---|
| `items` | `ScenarioSummary[]` | 按 `scenario_id` 升序 |
| `total` | `integer` | `>=0` |

无分页；MVP 固定33个场景以内。

## 2. GET /api/v1/scenarios/{scenario_id}

响应 `200`：`ScenarioSnapshot` 去除运行时 `snapshot_hash` 的场景模板视图，并附 `allowed_override_ranges`。不存在返回 `404 NOT_FOUND`。

## 3. POST /api/v1/runs

### CreateRunRequest

| 字段 | 类型 | 必填 | 约束 |
|---|---|:---:|---|
| `scenario_id` | `EntityId` | 是 | 必须存在 |
| `overrides` | `ScenarioOverrides` | 是 | 用户已确认的最终值 |
| `strategy` | `fcfs \| single_agent \| multi_agent` | 是 | 闭集 |
| `reference_preference_set_id` | `EntityId \| null` | 是 | 正式评测可指定；普通运行为 null |

### CreateRunResponse

| 字段 | 类型 | 必填 | 说明 |
|---|---|:---:|---|
| `run_id` | `EntityId` | 是 | 新运行 |
| `status` | `literal["queued"]` | 是 | 初始状态 |
| `stage` | `literal["freeze_snapshot"]` | 是 | 首节点 |
| `snapshot_hash` | `Sha256Hex` | 是 | 已冻结快照 |
| `created_at` | `UtcTimestamp` | 是 | 创建时间 |

成功返回 `202`；未知场景 `404`；已有活动运行 `409 RUN_ALREADY_ACTIVE`；非法覆盖参数 `422 VALIDATION_ERROR`。相同请求不保证幂等，客户端不得自动重复 POST。

## 4. GET /api/v1/runs

查询参数：`limit: integer=20 (1..100)`、`offset: integer=0 (>=0)`、`status: RunStatus|null`。响应：

| 字段 | 类型 |
|---|---|
| `items` | `RunSummary[]` |
| `total` | `integer` |
| `limit` | `integer` |
| `offset` | `integer` |

排序固定为 `created_at desc, run_id asc`。

## 5. GET /api/v1/runs/{run_id}

### RunSummary

| 字段 | 类型 | 说明 |
|---|---|---|
| `run_id` | `EntityId` | 运行ID |
| `scenario_id` | `EntityId` | 场景ID |
| `strategy` | `fcfs \| single_agent \| multi_agent` | 策略 |
| `status` | `queued \| running \| paused \| completed \| failed` | 运行状态 |
| `stage` | `string` | 当前状态图节点 |
| `feasible` | `boolean \| null` | 未完成为 null |
| `selection_mode` | `consensus \| coordinator \| deterministic_fallback \| fcfs \| single_agent \| null` | 选择模式 |
| `degraded` | `boolean` | 是否发生模型/时限降级 |
| `created_at` | `UtcTimestamp` | 创建时间 |
| `updated_at` | `UtcTimestamp` | 更新时间 |

### RunDetail

`RunSummary` 全字段，加：`snapshot: ScenarioSnapshot`、`selected_option: SelectedOption|null`、`result: SimulationResult|null`、`last_event_seq: integer`、`pause_reason: string|null`、`failure: ApiError.error|null`、`replay_mode: boolean`。

不存在返回 `404 NOT_FOUND`。GET 均无副作用。

## 6. RunEvent

| 字段 | 类型 | 必填 | 说明 |
|---|---|:---:|---|
| `run_id` | `EntityId` | 是 | 所属运行 |
| `seq` | `integer` | 是 | 从1开始严格递增 |
| `stage` | `string` | 是 | 状态图节点 |
| `event_type` | `string` | 是 | 稳定机器类型 |
| `summary` | `string` | 是 | <=200字，不含思维链 |
| `payload` | `object<string, unknown>` | 是 | 对应已发布契约 |
| `created_at` | `UtcTimestamp` | 是 | 入库时间 |

事件必须先写入 Module 03 的 `run_events`，再由 Module 08 推送。其他模块通过 `RunEventWriter.append()` 写入，不直接操作表。

## 7. 持久化所有权

Module 03 唯一拥有 `runs`、`run_events` 和运行最终结果记录。`runs.snapshot_json` 是 Module 01 快照的不可变运行副本，不改变快照类型所有权。

## 8. 契约测试

Module 03 负责 202/404/409/422、排序、状态枚举、事件 seq 和响应 schema；前端契约测试不得接受额外未知业务字段作为逻辑依据。
