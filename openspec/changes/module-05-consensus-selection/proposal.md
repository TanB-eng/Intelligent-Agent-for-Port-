## Why

Module 04 已能产生经过确定性引擎验证的候选，但系统还不能让三方评价同一候选集、形成共同接受集合、选出并重放最终选项，也不能通过现有运行入口展示可追溯的协调结果。Module 05 需要补齐这一单轮纵向切片，同时发布可由 Module 06 安全组合的无共识分支和唯一兜底算法。

## What Changes

- 新增三角色结构化响应校验、完整覆盖检查、共同接受集合计算和持久化。
- 新增恰一共识直选、多共识协调选择、无共识/非法协调输出的确定性最小遗憾选择。
- 新增 Module 05 所有的 `CoordinationOutcome`、`DecisionTrace`、单轮公开结果及三张 app.db 表。
- 新增冻结快照三哈希重放门；任何不匹配使运行失败且不发布完成报告。
- 新增可组合的 `SingleRoundSubgraph`：Module 05 当前切片可直接兜底，Module 06 可截获 `no_consensus` 后插入让步与第二轮。
- 在不新增 HTTP 路由的前提下，最小扩展现有运行 API：启用 `multi_agent` 单轮执行，并在 `RunDetail` 组合 Module 05 只读结果。
- 挂载 `/negotiation` 与 `/reports`，展示真实运行的评价、异议、选择依据、最终甘特图和报告。
- 不实现让步、第二轮、SSE/checkpoint、时延预算、单智能体或正式评测；不改变 Module 02 黄金输出或 Module 04 候选逻辑。

## Capabilities

### New Capabilities

- `negotiation-response-consensus`: 三角色响应闭集校验、候选完整覆盖、持久化和共同接受集合。
- `consensus-selection-fallback`: 唯一共识直选、多共识协调、无共识/非法输出的确定性兜底及可组合单轮分支。
- `consensus-persistence-replay`: Module 05 三表所有权、D-039 gateway 边界、协调结果/追踪和三哈希重放完整性门。
- `consensus-reporting-frontend`: 协商时间线、选择/异议、最终甘特图与决策报告的两个既有挂载点。

### Modified Capabilities

- `scenario-run-api`: 将已实现策略门从仅 `fcfs` 收窄为拒绝 `single_agent`，启用 `multi_agent`，并扩展 `RunDetail` 的 Module 05 只读字段。
- `run-lifecycle-persistence`: 允许 Module 05 作为第二个 gateway 消费者创建/写入三张自有表，并通过公开 RunService/EventWriter 完成或失败多智能体运行。

## Impact

- 主要新增目录：`server/app/modules/consensus_selection/`、`web/src/features/consensus_selection/`、三层 Module 05 测试目录。
- 公共契约：第5节由 1.2 递增至 1.3，第6节由 1.2 递增至 1.3；无 Module 02/04 字段或哈希变化。
- 受控跨所有权适配：Module 04 包根发布唯一 `create_candidate_runtime` factory；Module 03 中仅限启用策略执行和组装 `RunDetail` 所需的精确契约/服务/路由文件；Module 00 平台 smoke 仅翻转 `/negotiation`、`/reports` 的 mounted 断言。
- 数据：新增 `negotiation_responses`、`selected_options`、`decision_traces`；开发期可重建，无迁移/回填；不访问其他模块表。
- 依赖：复用既有 Pydantic、SQLAlchemy、LangGraph、React、Ant Design、ECharts、Vitest、pytest、Playwright，不新增或升级依赖。
- 兼容性：FCFS API、状态机、活动槽、Module 02 三哈希和 Module 04 CandidateService 保持不变；`single_agent` 继续返回 422。
