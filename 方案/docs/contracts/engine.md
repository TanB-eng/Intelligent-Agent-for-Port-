# 确定性引擎契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 02 — deterministic-engine
Consumers: Module 03, 04, 05, 06, 09, web
```

## 1. ResolvedPolicy

| 字段 | 类型 | 必填 | 说明 |
|---|---|:---:|---|
| `policy_schema_version` | `string` | 是 | 契约版本 |
| `vessel_priority_order` | `EntityId[]` | 是 | 每艘船恰出现一次 |
| `berth_preferences` | `object<EntityId, EntityId[]>` | 是 | 船舶到兼容泊位顺序 |
| `requested_crane_counts` | `object<EntityId, integer>` | 是 | 每船 `1..max_crane_count` |
| `start_windows` | `object<EntityId, {earliest_minute: integer, latest_minute: integer}>` | 是 | earliest<=latest |
| `accepted_delay_minutes` | `object<EntityId, integer>` | 是 | `>=0` |
| `protected_cargo_batch_ids` | `EntityId[]` | 是 | 紧急保护不得被取消 |
| `cargo_orders` | `object<EntityId, EntityId[]>` | 是 | 每船批次恰出现一次 |
| `source_action_ids` | `EntityId[]` | 是 | 来源追踪 |
| `snapshot_hash` | `Sha256Hex` | 是 | 必须匹配输入快照 |
| `engine_version` | `string` | 是 | 规则版本 |
| `policy_hash` | `Sha256Hex` | 是 | 对策略字段计算 |

## 2. RecoveryPlan

### VesselAssignment

| 字段 | 类型 | 说明 |
|---|---|---|
| `vessel_id` | `EntityId` | 输入船舶 |
| `berth_id` | `EntityId` | 兼容泊位 |
| `start_minute` | `RelativeMinute` | 不早于 ETA/重开 |
| `end_minute` | `RelativeMinute` | `>start`，15分钟粒度 |
| `crane_count` | `integer` | 固定到作业结束 |

### CargoCompletion

| 字段 | 类型 | 说明 |
|---|---|---|
| `cargo_batch_id` | `EntityId` | 批次 |
| `sequence` | `integer` | 同船从0连续 |
| `completion_minute` | `RelativeMinute` | 按累计 TEU 计算 |
| `met_connection_deadline` | `boolean \| null` | 无截止时间为 null |

### RecoveryPlan 字段

| 字段 | 类型 | 必填 |
|---|---|:---:|
| `assignments` | `VesselAssignment[]` | 是 |
| `cargo_completions` | `CargoCompletion[]` | 是 |
| `snapshot_hash` | `Sha256Hex` | 是 |
| `policy_hash` | `Sha256Hex` | 是 |
| `engine_version` | `string` | 是 |
| `plan_hash` | `Sha256Hex` | 是 |

## 3. 指标

### EfficiencyMetrics

| 字段 | 类型 | 说明 |
|---|---|---|
| `urgent_ontime_teu` | `TeuCount` | 整数分子 |
| `urgent_total_teu` | `TeuCount` | 0时比例 N/A |
| `urgent_missed_teu` | `TeuCount` | total-ontime |
| `total_vessel_delay_minutes` | `DurationMinute` | 所有船延误和 |
| `max_vessel_delay_minutes` | `DurationMinute` | 最大单船延误 |
| `recovery_minutes` | `DurationMinute` | 最后作业结束减重开时刻 |
| `simulated_loss_cents` | `MoneyCents` | 必须标注合成场景估算 |
| `changed_berth_count` | `integer` | 相对台风前原始计划 |

### CoordinationMetrics

| 字段 | 类型 | 说明 |
|---|---|---|
| `stakeholder_acceptance_count` | `integer` | `0..3` |
| `unanimous_consensus` | `boolean` | 三方均接受 |
| `objecting_agent_count` | `integer` | `0..3` |
| `overridden_objection_count` | `integer` | `0..3` |
| `forced_selection` | `boolean` | 是否兜底 |
| `applied_concession_count` | `integer` | `>=0` |
| `role_preference_satisfaction` | `object<role, RatioCount \| null>` | 无有效动作为 null |
| `min_role_preference_satisfaction` | `RatioCount \| null` | 排除 N/A 角色 |

## 4. SimulationResult

| 字段 | 类型 | 必填 | 不变量 |
|---|---|:---:|---|
| `feasible` | `boolean` | 是 | 业务可行性 |
| `plan` | `RecoveryPlan \| null` | 是 | feasible=false 时必须为 null |
| `infeasible_reasons` | `string[]` | 是 | feasible=true 时为空 |
| `efficiency_metrics` | `EfficiencyMetrics \| null` | 是 | feasible=false 时为 null |
| `coordination_metrics` | `CoordinationMetrics \| null` | 是 | FCFS 可为 null |
| `metrics_version` | `string` | 是 | 公式版本 |
| `metrics_hash` | `Sha256Hex \| null` | 是 | 无计划为 null |

正式 `ResolutionOption` 只能引用 `feasible=true` 的结果。引擎不输出带硬约束违规的计划；无解返回 `completed + feasible=false`，不生成“最小损失可执行方案”。

## 5. 来源追踪

| 类型 | 必填字段 |
|---|---|
| `PolicyProvenance` | policy_field、action_ids、concession_ids、default_rule_ids |
| `PlanProvenance` | plan_field、policy_hash、scheduler_rule_id、engine_version |
| `MetricProvenance` | metric_name、plan_hash、formula_id、metrics_version、input_fields |

来源追踪证明数据来源，不宣称模型动作与业务结果之间的科学因果。

## 6. 调度与哈希不变量

- 时间为整数分钟，区间为 `[start,end)`；
- 作业期间岸桥数固定，同泊位区间不重叠；
- 任意时刻岸桥总数不超过资源日历；
- `raw_minutes=ceil(60×TEU/(cranes×rate))`，再向上取整至15分钟；
- 规划范围为重开后4320分钟；
- 哈希链：`snapshot_hash → policy_hash → plan_hash → metrics_hash`；
- 给定相同 Snapshot、Policy、engine_version、metrics_version，输出逐字段一致。

## 7. 纯函数接口

```text
build_schedule(snapshot: ScenarioSnapshot, policy: ResolvedPolicy) -> RecoveryPlan | Infeasible
simulate(snapshot: ScenarioSnapshot, plan: RecoveryPlan) -> SimulationResult
build_fcfs_policy(snapshot: ScenarioSnapshot) -> ResolvedPolicy
replay(snapshot, policy) -> {plan, result, hash_match}
```

接口无 I/O、无时钟、无随机数、无模型依赖。

## 8. 错误与测试

- 非法策略字段：领域校验失败，不进入调度；
- 哈希重放不一致：`500 INTEGRITY_CHECK_FAILED` 且运行 failed；
- Module 02 负责计划、指标、半开区间、容量、时长公式和三结果哈希黄金测试；
- 30个回归场景重复运行必须逐字段一致。
