# 场景与冻结快照契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 01 — scenario-data
Consumers: Module 02, 03, 04, 07, 09, web
```

## 1. ScenarioSummary

| 字段 | 类型 | 必填 | 约束/说明 |
|---|---|:---:|---|
| `scenario_id` | `EntityId` | 是 | 稳定场景 ID |
| `scenario_version` | `string` | 是 | 语义版本，例如 `1.0.0` |
| `name` | `string` | 是 | 1–80 字 |
| `description` | `string` | 是 | 1–300 字 |
| `preset_kind` | `basic \| competition \| pressure \| regression` | 是 | 闭集 |
| `synthetic_data` | `boolean` | 是 | MVP 固定为 true |
| `default_closure_minutes` | `integer` | 是 | `0..1440` |
| `berth_count` | `integer` | 是 | `>=1` |
| `crane_capacity` | `integer` | 是 | `>=1` |

## 2. ScenarioOverrides

| 字段 | 类型 | 必填 | 约束/说明 |
|---|---|:---:|---|
| `closure_minutes` | `integer \| null` | 是 | `0..1440`；null 使用场景默认值 |
| `closed_berth_ids` | `EntityId[]` | 是 | 去重排序；必须属于场景 |
| `available_crane_count` | `integer \| null` | 是 | `1..场景岸桥总数`；null 使用默认容量 |

显式表单参数是创建运行的最终输入；自然语言解析只生成建议值。

## 3. 资源与实体

### ResourceCapacityInterval

| 字段 | 类型 | 约束 |
|---|---|---|
| `start_minute` | `RelativeMinute` | 必须小于 end |
| `end_minute` | `RelativeMinute` | 半开区间 `[start,end)` |
| `capacity` | `integer` | `>=0` |

### Berth

| 字段 | 类型 | 约束 |
|---|---|---|
| `berth_id` | `EntityId` | 场景内唯一 |
| `name` | `string` | 非空 |
| `compatible_vessel_ids` | `EntityId[]` | 排序去重，空数组表示按尺寸规则均可 |
| `availability` | `ResourceCapacityInterval[]` | 不重叠，capacity 只允许0或1 |

### Vessel

| 字段 | 类型 | 约束 |
|---|---|---|
| `vessel_id` | `EntityId` | 场景内唯一 |
| `name` | `string` | 非空 |
| `eta_minute` | `RelativeMinute` | 整数分钟 |
| `workload_teu` | `TeuCount` | 必须等于所属货物批次 TEU 之和 |
| `max_crane_count` | `integer` | `>=1` 且不超过场景总容量 |
| `original_berth_id` | `EntityId` | 必须存在且兼容 |
| `original_start_minute` | `RelativeMinute` | 台风前原计划 |

### CargoBatch

| 字段 | 类型 | 约束 |
|---|---|---|
| `cargo_batch_id` | `EntityId` | 场景内唯一 |
| `vessel_id` | `EntityId` | 必须引用已有船舶 |
| `teu` | `TeuCount` | `>=1` |
| `criticality` | `emergency \| cold_chain \| normal` | 闭集 |
| `connection_deadline_minute` | `RelativeMinute \| null` | normal 可为 null；其他类型必填 |
| `original_sequence` | `integer` | 同船从0连续编号 |

### CostParameters

| 字段 | 类型 | 约束 |
|---|---|---|
| `delay_cost_cents_per_minute` | `MoneyCents` | 模拟参数 |
| `miss_penalty_cents_per_teu` | `MoneyCents` | 模拟参数 |
| `berth_change_cost_cents` | `MoneyCents` | 模拟参数 |

## 4. ScenarioSnapshot

| 字段 | 类型 | 必填 | 说明 |
|---|---|:---:|---|
| `scenario_id` | `EntityId` | 是 | 来源场景 |
| `scenario_version` | `string` | 是 | 来源版本 |
| `snapshot_schema_version` | `string` | 是 | 本契约版本 |
| `scenario_start_at` | `UtcTimestamp` | 是 | 仅用于展示，不参与相对分钟计算 |
| `planning_horizon_minutes` | `integer` | 是 | MVP 固定4320 |
| `overrides` | `ScenarioOverrides` | 是 | 已确认参数 |
| `berths` | `Berth[]` | 是 | 按 berth_id 排序 |
| `crane_capacity_calendar` | `ResourceCapacityInterval[]` | 是 | 不重叠 |
| `vessels` | `Vessel[]` | 是 | 按 vessel_id 排序 |
| `cargo_batches` | `CargoBatch[]` | 是 | 按 cargo_batch_id 排序 |
| `crane_rate_teu_per_hour` | `integer` | 是 | `>=1` |
| `cost_parameters` | `CostParameters` | 是 | 模拟参数 |
| `snapshot_hash` | `Sha256Hex` | 是 | 对不含本字段的规范化快照计算 |

运行创建后快照不可变。所有模型引用的实体 ID 必须来自该快照。

## 5. canonical_json_sha256

Module 01 唯一拥有规范化算法：

1. 字符串执行 Unicode NFC；
2. 对象键按 Unicode 码点升序；
3. JSON 使用 UTF-8、无空白、保留数组顺序；
4. 语义为集合的 ID 数组先去重并排序；
5. 所有业务数值为整数，拒绝 NaN、Infinity 和浮点；
6. 计算 SHA-256，输出64位小写十六进制。

Module 02 复用此函数计算后续哈希，不得实现第二套规范化规则。

## 6. 示例

```json
{"scenario_id":"competition-main","scenario_version":"1.0.0","snapshot_schema_version":"1.0","scenario_start_at":"2026-07-14T00:00:00Z","planning_horizon_minutes":4320,"overrides":{"closure_minutes":480,"closed_berth_ids":[],"available_crane_count":4},"berths":[],"crane_capacity_calendar":[{"start_minute":0,"end_minute":4320,"capacity":4}],"vessels":[],"cargo_batches":[],"crane_rate_teu_per_hour":20,"cost_parameters":{"delay_cost_cents_per_minute":100,"miss_penalty_cents_per_teu":10000,"berth_change_cost_cents":50000},"snapshot_hash":"0000000000000000000000000000000000000000000000000000000000000000"}
```

示例哈希仅表示字段形状，黄金测试必须用真实规范化结果替换，不得把零哈希作为合法生产值。

## 7. 错误与测试

- 未知实体、重复 ID、越界覆盖参数：`422 VALIDATION_ERROR`；
- 场景不存在：`404 NOT_FOUND`；
- Module 01 负责 schema、冻结、排序和黄金哈希测试；
- “不可行/资源紧张”属于 Module 02 求解语义，不在 Module 01 通过标签自证。
