# 提案、候选、协商与让步契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 04 (proposal/candidate), Module 05 (consensus/selection), Module 06 (concession)
Consumers: Module 02, 03, 08, 09, web, tests
```

本文件按类型标注唯一所有者；共同存放不代表共同拥有。

## 1. Module 04：提案动作

### ProposalAction 通用字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `action_id` | `EntityId` | 提案内唯一 |
| `action_type` | 七类判别值 | 决定 parameters 结构 |
| `target_entity_ids` | `EntityId[]` | 必须来自快照 |
| `source_refs` | `string[]` | 场景字段路径或规则ID |
| `rationale` | `string` | 1–200字业务理由，不含思维链 |

七类闭集：

| action_type | owner_role | parameters |
|---|---|---|
| `set_vessel_priority` | port | `{ordered_vessel_ids: EntityId[]}` |
| `set_berth_preference` | port | `{vessel_id: EntityId, ordered_berth_ids: EntityId[]}` |
| `request_crane_count` | port | `{vessel_id: EntityId, crane_count: integer>=1}` |
| `request_start_window` | carrier | `{vessel_id: EntityId, earliest_minute: integer, latest_minute: integer}` |
| `accept_delay` | carrier | `{vessel_id: EntityId, max_delay_minutes: integer>=0}` |
| `protect_cargo_batch` | cargo_owner | `{cargo_batch_id: EntityId}` |
| `set_cargo_order` | cargo_owner | `{vessel_id: EntityId, ordered_batch_ids: EntityId[]}` |

### AgentProposal

| 字段 | 类型 | 说明 |
|---|---|---|
| `proposal_id` | `EntityId` | 稳定ID |
| `run_id` | `EntityId` | 所属运行 |
| `agent_role` | `port \| carrier \| cargo_owner` | 三业务角色 |
| `actions` | `ProposalAction[]` | 至少1项 |
| `snapshot_hash` | `Sha256Hex` | 必须匹配冻结快照 |
| `prompt_version` | `string` | 审计 |
| `model_version` | `string` | 实际响应元数据 |

未知实体、越权动作、额外字段或越界参数使整份提案无效；允许一次定向修复。

## 2. Module 04：冲突与候选

### Conflict

| 字段 | 类型 | 说明 |
|---|---|---|
| `conflict_id` | `EntityId` | 冲突ID |
| `conflict_type` | `berth \| crane \| time_window \| preference` | 闭集 |
| `participant_roles` | `(port \| carrier \| cargo_owner)[]` | 排序去重 |
| `action_ids` | `EntityId[]` | 参与动作 |
| `resource_ids` | `EntityId[]` | 相关资源 |
| `start_minute` | `integer \| null` | 时间冲突起点 |
| `end_minute` | `integer \| null` | 时间冲突终点 |
| `description` | `string` | 引擎生成摘要 |

### CandidateEvaluation

| 字段 | 类型 | 说明 |
|---|---|---|
| `candidate_id` | `EntityId` | 枚举候选ID |
| `policy` | `ResolvedPolicy` | 候选策略 |
| `result` | `SimulationResult` | 可行或不可行结果 |
| `role_preference_counts` | `object<role, RatioCount \| null>` | 严格保留 |
| `pareto_dominated` | `boolean` | 是否被支配 |
| `retained_slot_codes` | `string[]` | 六槽位来源 |

### ResolutionOption

| 字段 | 类型 | 不变量 |
|---|---|---|
| `option_id` | `EntityId` | 候选集内唯一 |
| `candidate_set_id` | `EntityId` | 当前集合 |
| `policy` | `ResolvedPolicy` | 已验证策略 |
| `plan` | `RecoveryPlan` | 必须非空 |
| `result` | `SimulationResult` | `feasible=true` |
| `policy_hash` | `Sha256Hex` | 与策略一致 |
| `plan_hash` | `Sha256Hex` | 与计划一致 |
| `metrics_hash` | `Sha256Hex` | 与指标一致 |

### CandidateSet

| 字段 | 类型 | 说明 |
|---|---|---|
| `candidate_set_id` | `EntityId` | 每次重生成全新ID |
| `round_index` | `1 \| 2` | 协商轮次 |
| `options` | `ResolutionOption[]` | 最多6，按 option_id 排序 |
| `supersedes_candidate_set_id` | `EntityId \| null` | 第一轮为 null |
| `created_from_action_ids` | `EntityId[]` | 来源 |
| `created_from_concession_ids` | `EntityId[]` | 第一轮为空 |

旧集合标记 superseded 后，响应引用旧 `candidate_set_id` 返回 `409 STALE_CANDIDATE_SET`。

### ReferencePreferenceSet

| 字段 | 类型 | 说明 |
|---|---|---|
| `reference_preference_set_id` | `EntityId` | 场景+重复唯一 |
| `scenario_id` | `EntityId` | 场景 |
| `repeat_index` | `integer` | `>=0` |
| `proposals_by_role` | `object<role, AgentProposal>` | 三角色完整 |
| `preference_set_hash` | `Sha256Hex` | 规范化提案动作哈希 |

## 3. Module 05：评价与选择

### Rejection

| 字段 | 类型 | 说明 |
|---|---|---|
| `option_id` | `EntityId` | 被拒选项 |
| `reason_code` | `preference_violation \| delay_exceeded \| cargo_deadline_risk \| other_bounded` | 闭集 |
| `blocking_action_ids` | `EntityId[]` | 原始动作引用 |

### NegotiationResponse

| 字段 | 类型 | 说明 |
|---|---|---|
| `response_id` | `EntityId` | 响应ID |
| `agent_role` | `port \| carrier \| cargo_owner` | 角色 |
| `round_index` | `1 \| 2` | 轮次 |
| `candidate_set_id` | `EntityId` | 必须为当前集合 |
| `acceptable_option_ids` | `EntityId[]` | 当前集合子集 |
| `rejections` | `Rejection[]` | 覆盖所有未接受选项 |
| `selected_concession_id` | `EntityId \| null` | 仅第一轮可非空 |

`collect_option_responses` 只能在 `options` 非空时执行。

### SelectedOption

| 字段 | 类型 | 说明 |
|---|---|---|
| `option_id` | `EntityId` | 已验证选项 |
| `candidate_set_id` | `EntityId` | 当前集合 |
| `selection_mode` | `consensus \| coordinator \| deterministic_fallback` | 选择来源 |
| `trigger_reason` | `single_consensus \| multiple_consensus \| no_consensus \| invalid_coordinator_output \| time_budget` | 触发原因 |
| `rationale` | `string` | <=200字 |
| `objecting_agents` | `(port \| carrier \| cargo_owner)[]` | 稳定排序 |
| `overridden_objections` | `{agent_role: string, option_id: EntityId, reason_code: string}[]` | 被覆盖异议 |
| `consensus_set_option_ids` | `EntityId[]` | 共同接受集合 |

协调智能体只能从非空共识集合中选 `option_id`。恰一个共同接受选项直接选择；多个才调用协调者；无共识走让步或兜底。无冲突本身不构成跳过三方评价的条件。

### DecisionTrace

包含 `run_id`、提案/冲突/候选集/响应/让步/选择 ID 引用、最终三哈希和递增事件 seq 范围，不复制大对象。

## 4. Module 06：让步

### Concession

| 字段 | 类型 | 说明 |
|---|---|---|
| `concession_id` | `EntityId` | 让步ID |
| `conflict_id` | `EntityId` | 当前冲突 |
| `owner_agent` | `port \| carrier \| cargo_owner` | 动作所有者 |
| `target_action_id` | `EntityId` | 被放宽动作 |
| `patch_type` | `reduce_crane_one \| extend_window_30 \| remove_berth_preference \| lower_vessel_priority_one \| lower_non_emergency_cargo_one` | 五类闭集 |
| `patch` | `object<string, integer|string|null>` | 引擎生成、模型不可改写 |
| `predicted_effect` | `object<string, integer>` | 局部预估，整数 |

### ConcessionChoice

`agent_role`、`round_index=1`、`candidate_set_id`、`selected_concession_id|null`。每角色每轮最多一个。

### ConcessionBatchResult

| 字段 | 类型 | 说明 |
|---|---|---|
| `applied` | `boolean` | 是否整批成功 |
| `concession_ids` | `EntityId[]` | 选中集合 |
| `updated_action_ids` | `EntityId[]` | 成功后字段 |
| `realized_effect` | `object<string, integer> \| null` | 重算结果 |
| `error_code` | `string \| null` | 失败原因 |

同一 `action_id` 出现多个选中让步时，整批校验失败并返回 `CONCESSION_BATCH_CONFLICT`；不得按 ID 保留第一个。成功批次在一个事务内原子提交。紧急医疗保护不得取消；让步单向且每动作每运行最多一次；第二轮不生成新让步。

## 5. 空候选与终止

- 第一轮空候选且有可放宽偏好：只请求让步选择，不调用空集合接受/拒绝；
- 重生成后必须再次检查空候选；
- 第二轮仍空或删除全部软偏好仍无解：`completed + feasible=false`；
- 第二轮有可行候选但无共识：确定性最小遗憾兜底并记录异议。

## 6. 错误与契约测试

未知实体/越权动作 `422 VALIDATION_ERROR`；旧候选集 `409 STALE_CANDIDATE_SET`；未知/集合外选项 `422 UNKNOWN_OPTION_ID`；让步批次冲突为领域校验失败。Module 04/05/06 分别测试自己拥有的类型，Module 08 测状态恢复，Module 09 测同源评分。
