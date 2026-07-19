## Why

Module 03 已交付可冻结快照、持久化并异步执行 FCFS 的纵向切片，但系统尚不能把三方利益诉求转换为可验证、可比较的候选恢复方案。Module 04 现在需要在不提前承担共识、让步或运行编排的前提下，交付一个确定性、可审计、可供 Module 05 复用的提案到候选子流程。

## What Changes

- 新增港口、船公司、货主三角色的七类封闭 `ProposalAction`、确定性假模型剧本、并行收集和一次定向修复。
- 新增角色权限、冻结快照实体、参数、排序完整性、额外字段和快照哈希校验，并形成持久化 `ReferencePreferenceSet`。
- 新增确定性冲突检测、最多 144 个原始策略组合、规范化去重和对 Module 02 公共调度/仿真/重放接口的复用。
- 新增全部候选评估持久化、五指标 Pareto 筛选和最多 6 个选项的共识保护六槽位截断。
- 新增提案卡、冲突矩阵和候选对比的纯展示 React 组件；Module 05 后续负责 `/negotiation` 页面组合和生产运行编排。
- 修改 Module 03 的运行持久化能力，发布窄口径 `AppPersistenceGateway`，只共享 engine、session provider 和既有单写者 `submit`；`runs`/`run_events` 所有权和写入入口不变。
- 新增 Module 04 unit/integration/contract/smoke、30 场景 Pareto 大小 artifact、主场景平衡候选黄金测试和三项机制消融。
- 不新增 HTTP endpoint，不启用 `multi_agent`，不实现共识、让步、SSE、恢复或正式评测。

## Capabilities

### New Capabilities

- `structured-agent-proposals`: 三角色受限提案、一次修复、角色/实体/参数校验、持久化和 `ReferencePreferenceSet`。
- `deterministic-candidate-pipeline`: 确定性冲突检测、候选策略枚举/去重、Module 02 真引擎仿真和正式可行选项形成。
- `protected-candidate-selection`: 五指标 Pareto 筛选、严格偏好计数和六槽位共识保护截断。
- `candidate-comparison-components`: 契约驱动的提案、冲突和候选纯展示组件及边界状态。

### Modified Capabilities

- `run-lifecycle-persistence`: Module 03 发布共享 app.db engine/session/单写者参与网关，同时保持 `runs`/`run_events` 的唯一所有权和既有写入口。

## Impact

- 新增 Module 04 后端、前端和三层测试 owned paths，以及 `tests/artifacts/candidate-pareto-sizes.json`。
- 新增 app.db 五张 Module 04 唯一所有表；不修改 Module 03 两张表或迁移策略。
- 对 Module 03 `service.py`/`router.py` 仅允许发布窄口径持久化网关所需的最小跨所有权适配，不改变 HTTP、FCFS 或状态机。
- 公共契约第 5 节版本升至 1.2，第 6 节版本升至 1.2 并继续由 Module 04/05/06 按类型分节拥有；D-039 固化权限边界。
- Module 05/06/08/09 将只通过 Module 04 类型和 `ProposalService`/`CandidateService` 消费结果。
