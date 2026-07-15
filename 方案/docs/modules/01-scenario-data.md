# 01-scenario-data — 场景数据与快照契约

## 1. 模块目标

交付可加载、校验、冻结和规范化哈希的场景数据层，包括3个预设与30个回归场景；场景只声明结构性软需求前置条件，不作调度或求解结论。

## 2. 负责功能

实现 `ScenarioService`、Pydantic 场景模型、完整覆盖规划范围的资源日历、版本化 JSON、合成数据说明、`canonical_json_sha256` 和 `snapshot_hash`。每船保存原始计划及 `desired_recovery_window`、`desired_crane_count` 两个场景侧软需求输入。

## 3. 明确不负责

不计算调度、可行性、延误、成本或冲突结果；不把软需求字段传入调度语义，也不通过数据标签自证 `feasible`、`infeasible` 或 `scarcity`。这些求解语义全部属于 Module 02。

## 4. 用户旅程

操作者打开场景列表 → 查看基础/主/压力场景摘要 → 选择场景并填写允许覆盖参数 → 系统校验并生成不可变快照。

## 5. 前端页面/组件

无。本模块只提供场景数据与服务；场景控制台由 Module 03 拥有。

## 6. 后端 API

无 HTTP endpoint。Module 03 调用 `ScenarioService` 暴露场景 API。为兼容 Module 00“每个业务包均提供 router descriptor”的自动发现约定，本模块包含一个空 `APIRouter` descriptor，但它不注册任何 method/path。

## 7. 服务/业务逻辑

场景列表/详情加载、引用完整性校验、排序规范化、覆盖参数应用、资源日历构建、快照冻结与哈希。`planning_horizon_minutes=4320` 表示以港口重开时刻为锚点的规划时长；冻结时把封港时长、关闭泊位和可用岸桥数确定性编译进完整覆盖 `[0, closure_minutes+4320)` 的泊位/岸桥日历。源场景日历仍须完整覆盖 `[0,4320)`，冻结时将其末段容量延续至快照终点。

## 8. 本模块拥有的数据表/数据结构

拥有 `ScenarioSummary`、`ScenarioOverrides`、`ResourceCapacityInterval`、`DesiredRecoveryWindow`、泊位/船舶/货物/成本模型、原始计划、`ScenarioSnapshot` 和 `snapshot_hash`。原始计划逐船保存 `original_berth_id`、`original_start_minute`、`original_end_minute`、`original_crane_count`；场景只存在 JSON，不建立 `scenarios` 表。

## 9. 本模块拥有的文件和目录

`server/app/modules/scenario_data/`、`server/data/scenarios/`、`tests/unit/scenario_data/`、`tests/integration/scenario_data/`、`tests/smoke/scenario_data/`。

## 10. 公共契约

拥有 `方案/docs/contracts/前后端对接文档.md#module-01-scenario`。公开 `list_scenarios()`、`get_scenario(id)`、`freeze_snapshot(id, overrides)` 和 `canonical_json_sha256(value)`；前三个方法的具体返回类型、稳定排序和 `NOT_FOUND`/`VALIDATION_ERROR` 语义由本模块 OpenSpec spec 锁定。Module 03 仅消费服务，不由本模块新增 HTTP 路由。

## 11. 依赖的前序模块

直接依赖 Module 00 的配置、错误和注册基座。

## 12. 依赖本模块的后续模块

Module 02、03、04、07、09 直接消费场景/快照契约。

## 13. 错误和边界情况

重复/未知 ID、非整数数值、资源区间空缺/重叠/越界、TEU 不守恒、越界覆盖、非法截止时间和快照修改均失败；错误使用 `VALIDATION_ERROR`/`NOT_FOUND`。资源日历必须连续完整覆盖规划范围。`emergency`、`cold_chain` 必须有衔接截止时间，`normal` 可为 null。

## 14. 测试方法

schema/引用/冻结/排序测试；资源日历完整覆盖与三个 override 编译测试；货物枚举/截止时间规则测试；主场景只断言结构性容量冲突前置条件；黄金 JSON/SHA-256；全部33个场景可加载；运行累计 `tests/smoke/`。

规划范围修正后的实施验证覆盖50项 unit/integration、2项后端累计 smoke、8项前端 Vitest 和4项 Playwright smoke。正闭港黄金 `snapshot_hash` 固定为 `518f8b52ba84517c00044e4c771999d3040a7d0b6778bff6579a8be0f7325afb`；最终命令与输出由 fix change 验收记录保留。

## 15. 验收标准

- 3个预设与30个回归 JSON 通过 schema；
- 主场景至少两艘船的 `desired_recovery_window` 重叠，且重叠的重开后区段中 `desired_crane_count` 整数和大于该段有效容量；断言不得输出求解结论；
- 相同业务输入的所有哈希参与字段与 `snapshot_hash` 完全一致，修改冻结对象失败；`scenario_start_at` 仅展示且明确排除在哈希输入外；
- 不使用 Module 02 占位函数，不在本模块自证可行/不可行。

## 16. 实施阶段摘要

OpenSpec change：`module-01-scenario-data`。阶段：契约模型 → 加载/校验 → 预设 → 回归集 → 哈希/冻结 → smoke。

## 17. 当前状态

模块01规划范围修正已实施、验证并归档。OpenSpec fix change `module-01-horizon-fix` 已同步稳定 `scenario-snapshot` spec，并归档到 `openspec/changes/archive/2026-07-15-module-01-horizon-fix/`。冻结日历终点为 `closure_minutes+4320`，`snapshot_schema_version` 为1.2；边界仍限于数据、加载、校验、冻结和哈希，不新增 HTTP endpoint、数据库或 Module 02 求解语义。下一步仍为模块02。

## 18. 开放问题/后续事项

已批准的契约取值：原始结束时间直接保存为 `original_end_minute`，不调用 Module 02 推导；无序 ID 集合仅为 `closed_berth_ids` 与 `compatible_vessel_ids`，其余公共数组按契约指定顺序保留。30个回归场景已按“结构骨架 + 主场景精修”交付并通过结构校验；求解语义在 Module 02 关闭。OpenSpec core profile 未安装独立 `/opsx:verify` workflow，本模块以逐 spec/manual verification 加 `openspec validate --strict` 完成等价核验，该例外已随归档记录保留。
