# 02-deterministic-engine — 确定性引擎

## 1. 模块目标

交付无 I/O、无时钟、无随机数和无模型依赖的调度、仿真、指标、FCFS 与重放内核。

## 2. 负责功能

构造式贪心调度、约束校验、批次完成时间、效率/协调指标、模拟成本、FCFS、策略/计划/指标哈希与 provenance。

## 3. 明确不负责

不负责候选枚举、智能体、共识、让步、HTTP、数据库或前端；不宣称全局最优。

## 4. 用户旅程

上游传入冻结快照和策略 → 引擎返回可行计划与整数指标，或返回无计划的不可行诊断 → 最终选择用同输入重放核对哈希。

## 5. 前端页面/组件

无。前端只能渲染消费者返回的引擎结果。

## 6. 后端 API

无 HTTP 路由，只发布纯 Python 接口。

## 7. 服务/业务逻辑

`build_fcfs_policy`、`build_schedule`、`validate_plan`、`simulate`、`replay`；规则以 `engine.md` 为准。

## 8. 本模块拥有的数据表/数据结构

拥有 `ResolvedPolicy`、`RecoveryPlan`、`SimulationResult`、效率/协调指标与三类 provenance；无数据库表。

## 9. 本模块拥有的文件和目录

`server/app/modules/deterministic_engine/`、`tests/unit/deterministic_engine/`、`tests/integration/deterministic_engine/`、`tests/smoke/deterministic_engine/`。

## 10. 公共契约

发布 `方案/docs/contracts/engine.md`，复用 Module 01 的 `scenario.md` 与 `canonical_json_sha256`。

## 11. 依赖的前序模块

直接依赖 Module 00 平台标量/错误约定和 Module 01 场景/哈希契约。

## 12. 依赖本模块的后续模块

Module 03、04、05、09 直接调用引擎；Module 06 通过 Module 04 CandidateService 使用。

## 13. 错误和边界情况

泊位重叠、岸桥超限、ETA/重开边界、半开区间、15分钟取整、72小时上限、零紧急货分母和哈希篡改均有确定结果。

## 14. 测试方法

TDD；人工可复算黄金计划/指标/三哈希；30场景重复运行；性质测试断言任何输出计划通过全部硬约束；累计 smoke 全跑。

## 15. 验收标准

- 黄金结果逐字段一致；30场景重复无差异；
- infeasible 标签场景无计划，scarcity 场景可行但延误大；
- FCFS 主场景可人工复算；
- 引擎代码零 I/O、模型、时钟和随机数依赖。

## 16. 实施阶段摘要

OpenSpec change：`module-02-deterministic-engine`。阶段：策略/规则 → 调度 → 仿真指标 → FCFS → 哈希重放 → 回归套件。

## 17. 当前状态

未开始；依赖 Module 01 已验证归档。

## 18. 开放问题/后续事项

无。规则变化必须递增 `engine_version`/`metrics_version` 并更新黄金测试和契约。
