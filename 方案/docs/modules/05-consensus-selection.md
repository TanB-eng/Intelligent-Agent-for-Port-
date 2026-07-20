# 05-consensus-selection — 单轮共识、协调选择与重放

## 1. 模块目标

交付一个可独立运行和测试的多智能体单轮决策纵向切片：三方对同一非空候选集作结构化评价，系统计算共同接受集合，按唯一共识、协调选择或确定性最小遗憾三种模式选出一个已验证选项，随后使用冻结快照重放三哈希并形成可查询、可展示的决策结果。

本模块只完成第一轮。它发布可供 Module 06 组合的单轮子图和确定性兜底算法，但不实现让步或第二轮。

## 2. 负责功能

- 校验并持久化三角色 `NegotiationResponse`，要求角色齐全、候选集合一致、接受与拒绝完整覆盖当前选项；
- 计算三个 `acceptable_option_ids` 的交集并稳定排序；
- 恰一共识直接选择且不调用协调模型；多个共识调用协调者且只能选择交集内 `option_id`；
- 无共识、协调输出修复后仍非法时，使用公开的确定性最小遗憾算法选择；
- 计算并持久化 `SelectedOption`、`CoordinationOutcome` 与 `DecisionTrace`；
- 通过 Module 02 `replay` 对最终策略、计划、指标三哈希逐项重放；
- 组装可供 Module 06/08 复用的 `SingleRoundSubgraph`；
- 通过既有运行 API 启用 `strategy=multi_agent` 的单轮切片，并展示评价时间线、选择依据、最终甘特图和决策报告。

## 3. 明确不负责

- 不生成或修改提案、冲突、候选策略、候选评估、Pareto 集合或六槽位截断；
- 不生成、推荐、应用或持久化让步，不进入第二轮，不处理旧候选 supersede；
- 不改变 Module 02 调度、指标、哈希载荷、版本或黄金值；
- 不实现单智能体策略、三臂评测、消融统计或正式评测报告；
- 不实现 SSE、checkpoint、断线恢复、暂停恢复、55/85 秒预算或历史回放；
- 不直接读写 `runs`、`run_events` 或 Module 04 的五张表，不使用共享 session 绕过所有者服务；
- 不新增 HTTP 路由，不修改平台入口、固定路由表、构建策略或无关模块实现。

## 4. 用户旅程

用户以 `multi_agent` 创建运行 → 三方查看 Module 04 发布的同一候选工作区 → 各自返回接受/拒绝 → 系统校验三份响应并求交集 → 恰一共识直接选、多个共识由协调者选、无共识执行明确标注的确定性兜底 → 冻结快照重放三哈希 → 运行完成后在协商页查看时间线和异议，在报告页查看选择模式、最终甘特图与决策报告。

若候选集合为空，不调用三方评价；该分支保持为候选/后续让步流程的显式终止或交接状态，不伪造 `SelectedOption`。

## 5. 前端页面/组件

- `/negotiation`：三角色接受/拒绝标记、拒绝原因和阻塞动作、共同接受集合、单轮时间线、选择模式与异议；
- `/reports`：`SelectedOption`、`CoordinationOutcome`、`DecisionTrace` 摘要、最终 `RecoveryPlan` 甘特图和三哈希重放状态；
- 复用 Module 04 `CandidateComparisonItem`/候选展示组件，不复制候选关联逻辑；
- 所有业务数字来自运行详情；模型理由标注为模型输出，交集、兜底排序、指标和重放标注为系统/引擎计算；
- 首次接管两个平台挂载点时，仅在用户批准本 OpenSpec tasks 后，按 D-038 最小修改 `web/tests/smoke/project_setup/routes.spec.ts` 中对应 `mounted` 断言。

## 6. 后端 API

不新增路由。受控扩展 Module 03 已有契约与适配：

- `POST /api/v1/runs` 在 Module 05 交付后允许 `strategy=fcfs|multi_agent`，`single_agent` 仍返回现有 `422 VALIDATION_ERROR`；
- `GET /api/v1/runs/{run_id}` 的 `RunDetail` 增加 Module 05 所有的只读字段：`negotiation_responses`、`coordination_outcome`、`decision_trace`；未进入/未完成相应阶段时使用空数组或 null；
- `selected_option` 与 `result` 继续使用既有字段；全部运行状态写入只经过 `RunService`，事件只经过 `RunEventWriter`；
- 哈希不一致映射为 `500 INTEGRITY_CHECK_FAILED` 并由 `RunService` 将运行置为 `failed`。

该扩展需要对 `server/app/modules/run_api_frontend/` 中精确列入获批 tasks 的契约/服务/路由文件做最小跨所有权适配；不得改变 FCFS、活动槽、状态枚举、HTTP 路径或 Module 03 表结构。

## 7. 服务/业务逻辑

- `ConsensusService`：校验三份响应、求交集、持久化响应/选择/结果/追踪，并提供按 `run_id` 的只读决策 bundle；
- `CoordinatorSelector`：仅在共同接受集合多于一个时调用结构化模型；输出未知或集合外 option 时定向修复一次，仍非法则以 `invalid_coordinator_output` 触发兜底；
- `DeterministicFallback`：按 `objecting_agent_count → urgent_missed_teu → simulated_loss_cents → total_vessel_delay_minutes → recovery_minutes → option_id` 升序选择；
- `ReplayVerifier`：调用 Module 02 `replay(snapshot, policy, expected_hashes)`，要求三个匹配布尔值全部为真；
- `SingleRoundSubgraph`：只编排非空第一轮候选的评价、交集、选择、重放和报告；其公开结果明确区分 `selected`、`no_consensus` 与 `empty_candidate_set`，Module 06 可在 `no_consensus` 后插入让步，也可复用公开兜底；
- Module 05 的当前可运行切片在无共识时调用兜底；Module 06 接管组合图后，由 Module 06 决定先让步/第二轮还是调用同一兜底算法。

## 8. 本模块拥有的数据表/数据结构

唯一拥有：

- `negotiation_responses`：三角色结构化响应；
- `selected_options`：最终选项、选择模式、触发原因和被覆盖异议；
- `decision_traces`：小对象 ID 引用、最终三哈希、事件 seq 范围和协调结果；
- 第6节 Module 05 类型：`Rejection`、`NegotiationResponse`、`SelectedOption`、`CoordinationOutcome`、`DecisionTrace` 及单轮公开结果类型。

三张表通过 D-039 `AppPersistenceGateway.submit` 写入并使用自己的 metadata 初始化；不拥有 `runs`、`run_events`、Module 04 五张表、计划、指标、让步或 checkpoint 数据。开发期 schema 可重建，无 Alembic 迁移；不迁移或回填既有运行记录。

## 9. 本模块拥有的文件和目录

模块独占：

- `server/app/modules/consensus_selection/`
- `web/src/features/consensus_selection/`
- `tests/unit/consensus_selection/`
- `tests/integration/consensus_selection/`
- `tests/smoke/consensus_selection/`
- `web/tests/smoke/consensus_selection/`

规划/治理允许修改：

- `方案/docs/modules/05-consensus-selection.md`
- `方案/docs/contracts/前后端对接文档.md` 第5节最小消费适配与第6节 Module 05 分节
- `方案/docs/product.md`、`architecture.md`、`progress.md`、`decisions.md`
- 已归档 OpenSpec：`openspec/changes/archive/2026-07-20-module-05-consensus-selection/`
- 同步目标：`openspec/specs/consensus-persistence-replay/`、`consensus-reporting-frontend/`、`consensus-selection-fallback/`、`negotiation-response-consensus/`、`run-lifecycle-persistence/`、`scenario-run-api/`

实施时须经本次人工批准的精确跨所有权例外：

- Module 03 运行契约/服务/路由中启用 `multi_agent` 与组装 Module 05 只读结果所必需的最小文件；
- `web/tests/smoke/project_setup/routes.spec.ts` 只翻转 `/negotiation`、`/reports` 的 `mounted` 断言。

不得修改 Module 02、Module 04、根依赖清单或锁文件；本模块不引入新依赖。

## 10. 公共契约

字段级权威为《前后端对接文档》：

- 拥有第6节 Module 05 类型和 `SingleRoundSubgraph`/`DeterministicFallback` 的公开语义；
- 消费第4节 `ResolutionOption` 所含策略/计划/指标及 `replay`/`ExpectedHashes`/`ReplayResult`；
- 消费第5节 `RunService`、`RunEventWriter`、`AppPersistenceGateway` 与既有运行 API；
- 仅通过 Module 04 `CandidateService.get_workspace(run_id, round_index=1) -> ProposalCandidateWorkspace | None` 和 `get_current_set(run_id, round_index=1) -> CandidateSet | None` 读取当前候选，不依赖其 repository、行模型或内部生成逻辑。

Module 06 只依赖 Module 05 发布的单轮结果、选择/协调结果类型和兜底接口，不导入本模块 repository 或表模型。Module 08/09 只使用公开读模型和运行契约。

## 11. 依赖的前序模块

直接单向依赖仅为：

- Module 00：结构化模型客户端、闭集校验与平台挂载机制；
- Module 02：纯函数 `replay` 和既有计划/指标契约；
- Module 03：`RunService`、`RunEventWriter`、`AppPersistenceGateway` 与运行 HTTP 契约；
- Module 04：`CandidateService` 只读工作区/候选集契约及第6节 Module 04 类型。

Module 01 仅为 Module 02/03 契约后的传递依赖，本模块不直接导入其内部服务。所有依赖编号小于05，无反向调用和循环。

## 12. 依赖本模块的后续模块

- Module 06：组合 `SingleRoundSubgraph`，在 `no_consensus` 后插入让步/重生成/第二轮，并复用 `DeterministicFallback`；
- Module 08：包装单轮/两轮执行以增加 checkpoint、恢复、SSE 和时延预算；
- Module 09：读取 `CoordinationOutcome`、选择与追踪数据用于同源评分；
- Module 10：展示最终协商与报告结果。

## 13. 错误和边界情况

- `options=[]`：不得调用评价模型，不生成虚假选择；
- 候选集不存在或已过期：`409 STALE_CANDIDATE_SET`；
- 响应角色重复/缺失、round 或 candidate_set 不一致、接受/拒绝未完整覆盖：`422 VALIDATION_ERROR`；
- 接受集合含未知/集合外 option，协调者选择集合外 option：`422 UNKNOWN_OPTION_ID`；协调者允许一次修复，仍非法转确定性兜底；
- 恰一共识：零次协调调用；多个共识：协调者只能选交集；
- 无共识：当前单轮切片用 `no_consensus` 兜底并显式记录反对者与覆盖异议；公开子图仍保留供 Module 06 截获的 `no_consensus` 分支；
- 响应、选择或追踪重复提交：以稳定业务键保证幂等或返回一致结果，不产生重复行；
- 任一三哈希不匹配：`500 INTEGRITY_CHECK_FAILED`、运行 `failed`，不发布完成报告；
- 模型传输失败遵循 Module 00 现有错误语义；SSE/暂停/预算降级留给 Module 08。

## 14. 测试方法

- 单元：响应覆盖校验、交集稳定排序、恰一/多/空共识、全接受/部分/全拒绝、兜底六级排序、协调非法与一次修复、协调结果计数、DecisionTrace 小对象引用；
- 持久化：三表 schema/外键/唯一约束、gateway 同 engine/session/单写者身份、command 仅访问三张自有表、禁止 Module 03/04 行模型和表名；
- 集成：使用假的 Module 00 模型、真实 Module 04 `CandidateService` 只读契约、真实 Module 02 replay、Module 03 RunService/EventWriter；覆盖成功完成与哈希篡改 failed；
- 前端：Vitest 覆盖时间线、异议、归因文案、N/A 比例、报告与甘特图；
- Module 05 smoke：后端一条多共识协调成功路径、一条无共识兜底路径、一条哈希篡改失败路径；Playwright 覆盖 `/negotiation` 和 `/reports` 的已挂载真实运行结果；
- 累计回归：分别运行 Module 00–05 的 unit/integration，完整 `tests/smoke`，全部前端 Vitest、production build 和完整 Playwright；复跑 Module 02 黄金 oracle，确认三哈希字面量不变；运行 OpenSpec strict validation、静态边界扫描和起点提交到 HEAD 的文件边界 diff。

## 15. 验收标准

- 三角色响应只评价同一非空当前候选集，接受与拒绝对全部 option 完整且互斥；
- 恰一共识不调用协调者；多个共识只在交集内选择；无冲突不能跳过三方评价；
- 无共识或协调修复后仍非法时，兜底严格使用公开六级排序并记录 `trigger_reason`、反对角色和覆盖异议；
- `CoordinationOutcome` 使用整数计数/`RatioCount|null`，不进入 `SimulationResult` 或 `metrics_hash`；
- 最终选项使用冻结快照重放，三哈希全部一致才完成；任一篡改使运行 `failed` 且无完成报告；
- Module 05 仅通过 CandidateService 只读接口、RunService/RunEventWriter 和 D-039 gateway 协作，无跨模块表访问；
- `multi_agent` 单轮运行可由既有 API 创建并在两个既有挂载点查看真实结果；`fcfs` 行为与 Module 02 黄金哈希不变，`single_agent` 仍受门禁；
- 新增 Module 05 三条高价值 backend smoke 和两个页面 Playwright 覆盖，全部前序累计 smoke、前端测试/build 和完整 Playwright 通过；
- 边界 diff 仅包含第9节 owned paths、获批治理/OpenSpec 文件和两类精确跨所有权例外，未解释违规为0。

## 16. 实施阶段摘要

OpenSpec change：`module-05-consensus-selection`；归档 ID：`2026-07-20-module-05-consensus-selection`。

阶段：契约/受控适配 → 响应与持久化 → 交集/协调/兜底 → 单轮子图与重放 → RunDetail/前端报告 → 模块与累计回归。OpenSpec `tasks.md` 是实施任务唯一权威；本节只保留阶段摘要。

## 17. 当前状态

Module 05 已按 OpenSpec change `module-05-consensus-selection` 完成实施、60/60任务和本地等价 `/opsx:verify` 门禁：三表持久化、三角色响应/交集、协调/兜底、冻结快照重放、现有运行 API 适配、`/negotiation` 与 `/reports` 均已交付。六份 delta specs 已同步为稳定 specs；用户确认后，change 已归档为 `openspec/changes/archive/2026-07-20-module-05-consensus-selection/`。

模块大小评估：一个主目标、六个独占目录、三张自有表、四个前序公开依赖、三类精确跨所有权适配；已在一个连贯 OpenSpec change 中完成理解、实现、测试和记录，无需拆分。

## 18. 开放问题/后续事项

- Module 05 已归档；后续修复必须另开 Module 05 fix change，不得从后续模块直接修改其内部实现。
- Module 06 必须通过公开 `no_consensus` 分支组合让步和第二轮，不修改 Module 05 内部节点或复制兜底算法。
- Module 08 才加入 55/85 秒预算；Module 05 只保留 `time_budget` 触发原因的契约兼容性，不实现计时器。
