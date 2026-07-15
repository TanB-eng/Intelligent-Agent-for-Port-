# 02-deterministic-engine — 确定性引擎

## 1. 模块目标

交付无 I/O、无时钟、无随机数和无模型依赖的调度、仿真、指标、FCFS 与重放内核。

## 2. 负责功能

构造式贪心调度、约束校验、批次完成时间、效率指标、模拟成本、FCFS、策略/计划/指标哈希与 provenance；协调结果与协调指标归 Module 05。

## 3. 明确不负责

不负责候选枚举、智能体、共识、让步、HTTP、数据库或前端；不宣称全局最优。

## 4. 用户旅程

上游传入冻结快照和策略 → 引擎返回可行计划与整数指标，或返回无计划的不可行诊断 → 最终选择用同输入重放核对哈希。

## 5. 前端页面/组件

无。前端只能渲染消费者返回的引擎结果。

## 6. 后端 API

无 HTTP 路由，只发布纯 Python 接口。

## 7. 服务/业务逻辑

`build_fcfs_policy`、`build_schedule`、`validate_plan`、`simulate`、`replay`；规则以《前后端对接文档》第4节为准。

## 8. 本模块拥有的数据表/数据结构

拥有 `ResolvedPolicy`、`RecoveryPlan`、`SimulationResult`、效率指标与三类引擎 provenance；无数据库表。

## 9. 本模块拥有的文件和目录

`server/app/modules/deterministic_engine/`、`tests/unit/deterministic_engine/`、`tests/integration/deterministic_engine/`、`tests/smoke/deterministic_engine/`。

## 10. 公共契约

拥有 `方案/docs/contracts/前后端对接文档.md#module-02-engine`，复用第3节场景契约与 `canonical_json_sha256`。

## 11. 依赖的前序模块

直接依赖 Module 00 平台标量/错误约定和 Module 01 场景/哈希契约。

## 12. 依赖本模块的后续模块

Module 03、04、05、09 直接调用引擎；Module 06 通过 Module 04 CandidateService 使用。

## 13. 错误和边界情况

泊位重叠、岸桥超限、ETA/重开边界、半开区间、15分钟取整、72小时上限、零紧急货分母和哈希篡改均有确定结果。

## 14. 测试方法

TDD；人工可复算的比赛主场景 FCFS 黄金计划、效率指标与三哈希；模块自有手工夹具覆盖全部调度规则、冲突、无冲突、资源紧张与不可行分支；交付可读取 Module 01 所有的 `server/data/scenarios/regression-manifest.json` 并逐类验证的回归 harness，但本模块不创建或修改该 manifest 与30个场景；性质测试断言任何输出计划通过全部硬约束；累计 smoke 全跑。测试夹具和 harness 可以读取测试数据，生产引擎仍保持零 I/O。

## 15. 验收标准

- 黄金结果逐字段一致，策略/计划/指标三哈希使用 Module 01 的 `canonical_json_sha256` 与固定字面量核对；
- 模块自有夹具覆盖冲突、无冲突、资源紧张、不可行、绑定窗口、延误上限和受保护批次；任何可行输出均通过硬约束验证；
- 回归 harness 能读取 Module 01 sidecar manifest，并验证 `infeasible` 无计划、`scarcity` 可行且按 manifest 阈值产生大延误；30个正式回归场景的数据与分类验收延后至 `module-01-scenario-enrichment`；
- FCFS 主场景可人工复算；
- 引擎代码零 I/O、模型、时钟和随机数依赖。

## 16. 实施阶段摘要

OpenSpec change：`module-02-deterministic-engine`。阶段：策略/规则 → 调度 → 仿真指标 → FCFS → 哈希重放 → 回归套件。

## 17. 当前状态

实施、累计回归、边界审计和严格 OpenSpec 校验已完成，51/51 任务关闭。版本固定为 `engine-1` / `metrics-1` / policy schema `1.0`；主场景三哈希已用人工载荷与 Module 01 canonicalizer 锁定。change 已同步为三份稳定 capability specs 并归档，不开始 Module 03。

## 18. 开放问题/后续事项

1. **已满足的实施前置依赖**：独立 change `module-01-horizon-fix` 已把冻结后的资源日历覆盖修正为 `[0, closure_minutes + 4320)`，同步场景契约并更新受影响的 `snapshot_hash` 黄金值，归档提交为 `4a76f4b`；Module 02 按“重开后4320分钟”实施，不在本模块修改 Module 01 文件。
2. **模块后置依赖**：Module 02 完成后、Module 03 开始前，以独立 change `module-01-scenario-enrichment` 补齐30个真实回归场景和 Module 01 所有的 `server/data/scenarios/regression-manifest.json`；目标分布为10 conflict、8 no-conflict、8 scarcity、4 infeasible，本模块交付的 harness 负责验证。

任何可观察的调度/指标规则变化必须按契约递增 `engine_version`/`metrics_version`，并同步更新黄金推导、固定哈希和契约。
