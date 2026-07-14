# 01-scenario-data — 场景数据与快照契约

## 1. 模块目标

交付可加载、校验、冻结和规范化哈希的场景数据层，包括3个预设与30个回归场景。

## 2. 负责功能

实现 `ScenarioService`、Pydantic 场景模型、资源日历、版本化 JSON、合成数据说明、`canonical_json_sha256` 和 `snapshot_hash`。

## 3. 明确不负责

不计算调度、可行性、延误、成本或冲突结果；`infeasible/scarcity` 标签的求解语义由 Module 02 验证。

## 4. 用户旅程

操作者打开场景列表 → 查看基础/主/压力场景摘要 → 选择场景并填写允许覆盖参数 → 系统校验并生成不可变快照。

## 5. 前端页面/组件

无。本模块只提供场景数据与服务；场景控制台由 Module 03 拥有。

## 6. 后端 API

无 HTTP 路由。Module 03 调用 `ScenarioService` 暴露场景 API。

## 7. 服务/业务逻辑

场景列表/详情加载、引用完整性校验、排序规范化、覆盖参数应用、资源日历构建、快照冻结与哈希。

## 8. 本模块拥有的数据表/数据结构

拥有 `ScenarioSummary`、`ScenarioOverrides`、资源/泊位/船舶/货物/成本模型、`ScenarioSnapshot`。场景只存在 JSON，不建立 `scenarios` 表。

## 9. 本模块拥有的文件和目录

`server/app/modules/scenario_data/`、`server/data/scenarios/`、`tests/unit/scenario_data/`、`tests/integration/scenario_data/`、`tests/smoke/scenario_data/`。

## 10. 公共契约

拥有 `方案/docs/contracts/前后端对接文档.md#module-01-scenario`。公开 `list_scenarios()`、`get_scenario(id)`、`freeze_snapshot(id, overrides)` 和 `canonical_json_sha256(value)`。

## 11. 依赖的前序模块

直接依赖 Module 00 的配置、错误和注册基座。

## 12. 依赖本模块的后续模块

Module 02、03、04、07、09 直接消费场景/快照契约。

## 13. 错误和边界情况

重复/未知 ID、非整数数值、资源区间重叠、TEU 不守恒、越界覆盖、非法截止时间和快照修改均失败；错误使用 `VALIDATION_ERROR`/`NOT_FOUND`。

## 14. 测试方法

schema/引用/冻结/排序测试；主场景只断言结构性容量冲突前置条件；黄金 JSON/SHA-256；全部33个场景可加载；运行累计 `tests/smoke/`。

## 15. 验收标准

- 3个预设与30个回归 JSON 通过 schema；
- 主场景具备窗口重叠和请求容量>4的结构前置条件；
- 相同输入快照与 hash 完全一致，修改冻结对象失败；
- 不使用 Module 02 占位函数，不在本模块自证可行/不可行。

## 16. 实施阶段摘要

OpenSpec change：`module-01-scenario-data`。阶段：契约模型 → 加载/校验 → 预设 → 回归集 → 哈希/冻结 → smoke。

## 17. 当前状态

未开始；必须在 Module 00 验证、归档和交接后进入新上下文。

## 18. 开放问题/后续事项

30个回归场景可分批录入，但本模块关闭前必须全部通过结构校验；求解语义在 Module 02 关闭。
