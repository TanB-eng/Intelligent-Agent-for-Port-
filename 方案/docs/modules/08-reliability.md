# 08-reliability — SSE、checkpoint、暂停恢复与时延降级

## 1. 模块目标

在不改变 Module 05 选择语义和 Module 06 完整两轮图业务语义的前提下，为多智能体运行增加可持久化的阶段边界、实时事件续传、进程重启恢复、模型传输降级、55/85 秒预算和明确标注的历史回放，使刷新、断网和单进程重启不会丢失或重复执行已完成阶段。

本模块只有一个主目标：让现有完整两轮协调流程在单机单进程约束下可观察、可暂停、可恢复、可审计和可降级。

## 2. 负责功能

- `GET /api/v1/runs/{run_id}/events` SSE、`Last-Event-ID` 补发、15 秒心跳和补发/订阅切换期间的不丢不重；
- `POST /api/v1/runs/{run_id}/resume` 的 paused-only 恢复、checkpoint 校验、单活动运行约束和已完成阶段跳过；
- `GET /api/v1/runs/{run_id}/replay` 的只读历史回放包与显式 `historical_replay` 标识；
- `ReliabilityRunner` 对 Module 06 完整 `TwoRoundCoordinationGraph` 的可靠执行包装，以及比 Module 06 更高优先级的 `multi_agent` provider；
- LangGraph SQLite checkpointer 的 `checkpoints.db` 接入、版本化 checkpoint schema、单连接生命周期和运行恢复游标；
- Module 00 结构化模型客户端的可靠性包装：共享阶段 deadline、每阶段最多一次重试或修复、全运行最多两次额外传输重试、429/超时/5xx/网络错误归一化、延迟/tokens/实际模型版本审计；
- 55 秒软预算和 85 秒硬预算的单调时钟控制、预算状态持久化和确定性降级；
- 进程启动时将遗留 `queued|running` 运行转为 `paused`，并保留最后完成阶段和事件上界；
- 通过 Module 03 `RunService`、`RunEventWriter`、事件只读端口和既有 app.db 单写队列进行运行状态/事件协作；本模块只验证和消费该单写者，不取得 app.db 或 WAL 所有权；
- 可靠性状态条、连接状态、恢复按钮、软/硬预算标签和历史回放标识，并静态组合 Module 06 已发布的协商/报告视图。

## 3. 明确不负责

- 不重新实现或改变提案、冲突、候选、评价、共识、协调选择、让步、第二轮、兜底排序、不可行诊断或哈希重放语义；
- 不拥有或直接读写 `runs`、`run_events`、Module 04–06 业务表，不自行维护 app.db writer、WAL 或运行状态 SQL；
- 不修改 Module 00 基础传输接口，不拥有角色提示词或业务 schema，不保存完整提示词、原始模型响应、密钥或思维链；
- 不执行正式三臂评测、不实现 `single_agent`、不计算评测统计、不制作比赛材料；
- 不引入 Redis、Celery、外部消息队列、多进程协调、跨主机恢复或数据库迁移框架；
- 不把历史回放伪装为在线运行，不在没有当前可行候选时伪造时间预算兜底；
- 不接管 Module 05/06 的业务时间线、决策报告内容或类型所有权。

## 4. 用户旅程

操作者启动 `multi_agent` 运行 → `ReliabilityRunner` 从初始或已恢复 checkpoint 执行 Module 06 完整两轮图 → 页面通过 SSE 实时接收已先入库的 `RunEvent` → 刷新或断网后以最后 `seq` 补发并继续订阅 → 进程重启或可恢复故障后运行显示 `paused` 与最后完成阶段 → 操作者恢复且系统跳过已完成阶段 → 55 秒时对当前非空可行候选执行明确标注的时间预算兜底，或在无可行候选时暂停 → 85 秒时暂停并在存在兼容历史记录时提供明确标注的只读回放。

## 5. 前端页面/组件

本模块不新增顶级挂载路径。它拥有：

- SSE 数据源和基于 `Last-Event-ID` 的重连状态；
- `ReliabilityStatusBar`（连接、stage、最后 seq、预算、paused/failure 状态）；
- `ResumeRunAction`（仅 paused 可用，按 `error.code` 分支）；
- `HistoricalReplayBadge` 与只读回放数据源；
- `/negotiation`、`/reports` 的最终 route descriptor，静态组合 Module 06 已发布视图并添加可靠性外壳。

Module 05/06 继续拥有业务协商时间线、让步沿革和决策报告视图；Module 08 不复制这些组件。Module 06 移除自身两个 route descriptor 后不得反向导入 Module 08。

## 6. 后端 API

本模块拥有：

- `GET /api/v1/runs/{run_id}/events`：SSE 补发、心跳和实时订阅；
- `POST /api/v1/runs/{run_id}/resume`：仅恢复 paused 运行；
- `GET /api/v1/runs/{run_id}/replay`：返回兼容的、只读且明确标注的历史回放包。

请求、响应、状态码、错误码复用和字段形状以 `方案/docs/contracts/前后端对接文档.md#module-08-reliability` 为准。`GET /api/v1/runs/{run_id}` 仍归 Module 03；Module 08 只在自身契约中定义其可靠性扩展字段。

## 7. 服务/业务逻辑

- `ReliabilityRunner`：持有 Module 06 完整图端口、checkpoint adapter、预算控制器、可靠模型客户端和 Module 03 运行/事件端口；以优先级8登记 `multi_agent` executor/read model；
- `CheckpointAdapter`：只管理 `checkpoints.db`，按 `run_id + checkpoint_namespace + graph_version` 保存阶段游标、已完成阶段、预算计数和可安全重放的结构化结果引用；
- `ReliableStructuredModelClient`：包装 Module 00 `complete()`，不改变请求/响应类型，统一 deadline、额外重试总账和审计元数据；
- `SseBroker`：持久化补发优先，以 Module 03 事件只读端口读取 `seq > Last-Event-ID`，再订阅进程内通知；订阅切换以最后已发 seq 去重；
- `RecoveryCoordinator`：启动时暂停遗留活动运行，resume 前校验状态/checkpoint/graph 版本并从下一未完成阶段继续；
- `BudgetController`：使用可注入单调时钟；活动执行时间持久化，paused 等待不计入；55 秒禁止开始第二轮并在当前候选非空时调用 Module 05 既有 `DeterministicFallback(..., trigger_reason="time_budget")`，无当前可行候选则暂停；85 秒取消当前可靠性等待并暂停；
- `ReplayLoader`：只选择已完成、同场景/同策略且契约兼容的历史运行，返回显式来源，不创建新运行、不写事件。

为实现“恢复不得重算已完成阶段”，Module 06 必须提供窄的 checkpoint-aware continuation port：保持 `TwoRoundCoordinationGraph.run(run_id, snapshot)` 兼容，同时允许 Module 08 注入可靠模型客户端、阶段 checkpoint hook 和恢复游标。Module 08 不导入 Module 04–06 repository、行模型或内部节点，也不复制 Module 06 runtime 组装。

## 8. 本模块拥有的数据表/数据结构

- 唯一拥有 `checkpoints.db` 的 schema、连接、checkpoint namespace、生命周期和清理策略；MVP 不清理正式演示 checkpoint；
- 拥有可靠性只读/传输类型：`ReliabilityRunState`、`ReplayBundle`、`ResumeRunResponse`、SSE heartbeat payload、预算/降级枚举；
- checkpoint 只保存恢复所需的结构化状态、公共 ID 引用、累计活动时间、模型调用审计和版本；不保存完整提示词、原始响应、密钥或思维链；
- 不拥有 app.db 表。`runs`、`run_events` 和最终结果仍归 Module 03；运行状态和事件必须通过其公开 service/writer/read port；
- 不改变 Module 02 三哈希、Module 05 `CoordinationOutcome` 或 Module 06 `TwoRoundCoordinationResult` 的所有权和载荷。

## 9. 本模块拥有的文件和目录

默认 owned paths：

- `server/app/modules/reliability/`
- `web/src/features/reliability/`
- `tests/unit/reliability/`
- `tests/integration/reliability/`
- `tests/smoke/reliability/`
- `web/tests/smoke/reliability.spec.ts`

规划/治理 owned paths：

- `方案/docs/modules/08-reliability.md`
- `方案/docs/contracts/前后端对接文档.md#module-08-reliability`
- `openspec/changes/module-08-reliability/`
- 必要时更新 `方案/docs/architecture.md`、`progress.md`、`decisions.md`。

实施前必须由用户随 tasks 一并批准的受控共享边缘（不转移所有权）：

- Module 03：`server/app/modules/run_api_frontend/service.py`、`writer.py`、`models.py` 及其直接 unit/integration tests；前两者仅发布暂停/恢复和 `RunEvent` 按 seq 只读/订阅端口，`models.py` 仅向闭集 `RunDetail` 追加带安全默认值的可靠性只读字段；不得改表、HTTP 路径、FCFS、单写者语义或任何既有字段/枚举；
- Module 06 后端：`server/app/modules/concessions_fallback/runtime.py`、`graph.py`、包根导出及其直接 unit/integration tests，仅增加可注入客户端、阶段 hook/恢复游标和兼容 factory；不得改业务节点、两轮上限、让步、空候选或兜底语义；
- Module 06 前端：`web/src/features/concessions_fallback/routes.tsx` 及直接 route tests，仅把 `/negotiation`、`/reports` descriptor 交给 Module 08；Module 06 视图保持原所有者；
- Module 00 依赖清单：`server/pyproject.toml`、`server/uv.lock`，仅新增技术栈已批准且当前缺失的 `langgraph-checkpoint-sqlite>=3.1,<4` 并机械更新锁文件；不得修改其他依赖、构建配置或前端清单；
- Module 00 平台 smoke：仅在既有 D-038 mounted 断言确有变化时申请单独授权；本模块不预期改变挂载状态或稳定 URL。
- Module 07 累计 smoke：`tests/smoke/event_parse/test_event_parse_smoke.py` 仅把 ownership 比较冻结为其归档范围 `ba523de..78ad789`；其余断言不变，避免把后续获批清单变更追溯误判为 Module 07 违规。

上述精确路径之外的前序模块文件、根依赖清单、锁文件、数据库迁移和应用入口均不在范围内。若实现发现还需其他跨所有权文件，必须暂停、做影响分析并重新取得用户批准。

## 10. 公共契约

本模块拥有 `方案/docs/contracts/前后端对接文档.md#module-08-reliability`，发布：

- SSE 帧、`Last-Event-ID`、心跳、补发/订阅不丢不重语义；
- `ResumeRunResponse`、paused-only 恢复、checkpoint/graph 版本校验；
- `ReplayBundle` 和 `historical_replay` 明示规则；
- `ReliabilityRunState`、活动执行时间、模型审计、预算触发和降级字段；
- `ReliabilityRunner` 的 executor/read model 行为和 priority 8 组合规则；
- `checkpoints.db` 唯一所有权、敏感信息排除和恢复测试不变量。

本模块只消费以下已发布契约：

- Module 00：结构化模型客户端和公共 `ApiError`；
- Module 03：第5节运行契约、`RunService`、`RunEventWriter`、事件只读/订阅端口、策略 provider 注册和 app.db 单写者；
- Module 05：`SingleRoundSubgraph`、`DeterministicFallback`、`finalize_selection`、`ConsensusService` 只读服务；
- Module 06：`TwoRoundCoordinationGraph.run`/兼容 continuation port、`TwoRoundCoordinationResult` 和完整两轮 runtime read model。

不消费 Module 04 的内部服务或类型作为直接依赖；Module 04 只通过 Module 06 的完整图形成传递依赖。

## 11. 依赖的前序模块

直接单向依赖必须完整声明为：

- **Module 00**：结构化模型传输与平台错误契约；
- **Module 03**：运行状态、事件持久化/读取、单写者和 provider 注册；
- **Module 05**：时间预算兜底与选择/最终化公共服务；
- **Module 06**：完整两轮协调图与结果 read model。

声明 Module 05 单独一项是错误的：它既不能提供运行/事件状态，也不包含让步后的完整两轮图。依赖全部指向前序模块，无 Module 00/03/05/06 → 08 反向导入，无循环。

## 12. 依赖本模块的后续模块

- Module 09 使用 `ReliabilityRunner`、可靠模型审计和 checkpoint 隔离执行真实评测，但仍直接消费自身声明的前序公共契约；
- Module 10 使用 SSE、暂停恢复、预算和明确标注的历史回放演示路径。

## 13. 错误和边界情况

- 未知运行：SSE/resume/replay 返回 `404 NOT_FOUND`；
- `Last-Event-ID` 非整数或小于0：`422 VALIDATION_ERROR`；重复/旧 ID 只补发 `seq` 更大的事件；大于当前 seq 时等待新事件且不伪造缺口；
- 补发与实时订阅竞态：以持久化 seq 为真相去重，既不漏发也不重复业务事件；心跳不占业务 seq；
- 非 paused、重复 resume、终态 resume：`409 RUN_NOT_RESUMABLE` 且无副作用；paused 但 checkpoint 缺失/版本不兼容：同码并在 `details.reason` 明示；
- 进程重启：遗留 `queued|running` 变为 paused；resume 从下一未完成阶段继续，不能重发/重算已完成阶段；
- 模型 429/timeout/5xx/network：阶段最多一次重试或修复、全运行最多两次额外传输重试；耗尽后 paused，错误为 `MODEL_UNAVAILABLE`；
- 55 秒且当前候选非空：Module 05 时间预算兜底并标记 degraded；当前候选为空：paused，不允许从空集合兜底；
- 85 秒：paused、`hard_budget_triggered=true`；只有存在兼容历史记录时 `replay_available=true`；
- app.db 写锁：仍由 Module 03 writer 按既有规则串行；瞬时 checkpoint lock 有界重试，耗尽后 paused 且 `degradation_reason=storage_busy`；数据库损坏或 checkpoint 校验破坏进入 failed；
- 回放来源缺失/不兼容：`404 NOT_FOUND`，在线运行状态不变；回放响应必须带 `historical_replay` 和来源 run ID；
- SSE 断线、慢客户端或前端卸载只影响展示，不取消后台运行或改变状态；
- 哈希重放不一致/引擎不变量破坏仍为 failed，不得被 retry、resume 或 replay 掩盖。

## 14. 测试方法

- unit：虚拟单调时钟、预算边界、全局重试总账、错误归一、checkpoint schema/version、恢复游标、敏感字段排除、replay compatibility；
- integration：真实临时 `app.db` + `checkpoints.db`、Module 03 单写者、Module 06 完整图假模型、SSE 补发/实时竞态、paused-only resume、进程重启、并发写锁、priority 8 provider 和 read model；
- subprocess：在已完成多个阶段后杀死子进程，重启后断言既有模型调用计数/事件 seq/业务记录不增加，且只执行下一未完成阶段；
- frontend：断线重连、Last-Event-ID、重复帧去重、状态条、恢复错误、55/85 标签、历史回放显著标识、Module 06 视图静态组合；
- real model：凭据可用时先做1次连通性 smoke；只有至少3次完整主演示场景均成功并记录阶段延迟、input/output tokens、configured/actual model version 后才报告中位时延；真实模型测试不进 CI；
- boundary：静态扫描拒绝 Module 08 导入前序 repository/row/internal node、直接 SQL `runs|run_events`、修改 Module 02 哈希/Module 05 兜底/Module 06 业务语义、未批准依赖/锁文件和前序反向导入；
- cumulative：分别运行 Module 00–08 unit/integration、完整 backend smoke、Module 02 golden、全部 Vitest、production build 和完整 Playwright；不能用受影响子集替代累计套件。

## 15. 验收标准

- SSE 业务事件以持久化 `RunEvent.seq` 为唯一顺序，刷新/断线/补发订阅竞态下不丢不重，15 秒心跳不占 seq；
- 在至少两个已完成协调阶段后杀死并重启进程，运行进入 paused；resume 后已完成阶段的模型调用、业务记录和事件均不增加，只从下一未完成阶段继续；
- 非 paused 或无兼容 checkpoint 的 resume 返回稳定 `RUN_NOT_RESUMABLE`，不改变运行；
- 55 秒后不开始第二轮；当前可行候选非空时使用 Module 05 既有 `time_budget` 兜底并显示 `deterministic_fallback`，空候选时暂停且不伪造选项；
- 85 秒进入 paused；只有兼容历史运行存在时提供 `replay_available`，回放始终显示 `historical_replay` 和来源 run ID；
- 模型阶段遵守每阶段一次 retry-or-repair、全运行最多两次额外传输重试，并记录阶段延迟、tokens、configured/actual model version 和失败原因；
- app.db 业务写仍全部经过 Module 03 单写者，Module 08 只拥有 `checkpoints.db`，无 app.db 新表或迁移；
- 后端清单只新增 `langgraph-checkpoint-sqlite>=3.1,<4` 并机械更新 `server/uv.lock`，无其他 Python/npm 依赖、构建或锁文件变化；
- priority 8 `ReliabilityRunner` 成为 `multi_agent` 唯一最高 provider，Module 06 priority 6 兼容实现仍可独立回归且没有前序模块反向导入；
- 前端在稳定 `/negotiation`、`/reports` 上组合可靠性状态与 Module 06 原视图，无重复 route/mount、无业务时间线复制；
- 至少3次真实主演示场景完整运行后才报告中位时延；若未配置凭据则明确记录未运行，不伪造结果；
- Module 08 unit/integration/smoke、受控前序边缘测试、完整累计 backend smoke、Module 02 golden、全部前端测试/build/Playwright 和 OpenSpec strict validation 全部通过；
- ownership diff 仅包含本章第9节路径、批准的共享边缘、契约/OpenSpec/全局治理文档，未解释路径为0。

## 16. 实施阶段摘要

OpenSpec change：`module-08-reliability`，已归档为 `2026-07-21-module-08-reliability`。归档内 OpenSpec `tasks.md` 保留实施任务记录；摘要阶段为：

1. 审批/分支/基线、受控共享边缘与 checkpoint 依赖落锁；
2. Module 03 事件读取和暂停/恢复公共端口；
3. Module 06 checkpoint-aware continuation port 与可注入模型客户端；
4. `checkpoints.db`、可靠模型客户端和预算控制器；
5. `ReliabilityRunner`、priority 8 provider、进程重启恢复；
6. SSE/resume/replay API；
7. 前端可靠性外壳与 Module 06 route descriptor 交接；
8. 故障注入、真实模型受控 smoke、累计回归、边界审计和文档对账。

## 17. 当前状态

已实施、验证、同步并归档。change `module-08-reliability` 的 88 项任务全部完成，归档路径为 `openspec/changes/archive/2026-07-21-module-08-reliability/`；未启动 Module 09。交付包括 priority8 完整图包装器、独立 `checkpoints.db`、可靠模型调用/预算控制、SSE、paused-only resume、只读历史回放、Module 06 continuation seam，以及 `/negotiation`、`/reports` 可靠性外壳交接。最终累计证据：Module 00–08 unit/integration 分别为 16/53/126/21/31/27/35/23/40，backend smoke 15，Module 02 golden 5，Vitest 27 files/80 tests，production build 2093 modules，Playwright 18。归档同步主规格 27 条新增、1 条修改。模块规模为 backend 708 行、frontend 366 行、backend unit/integration/smoke 2488 行，28 条 delta requirements；仍保持一个可在单上下文审计的可靠性能力边界。未配置 `LLM_API_KEY`，真实 DeepSeek 连通性与三次完整运行未执行，不报告时延。

## 18. 开放问题/后续事项

- 当前无实施或归档阻塞。Module 08 已完成；Module 09 必须在新上下文中按其章程重新恢复。
- 若至少3次真实主演示场景的中位在线耗时仍超过60秒，只记录测量与新决策候选；不得擅自删除核心第一轮协商、放宽硬约束或修改 Module 05 兜底排序。
- `checkpoints.db` 首版允许开发期按版本重建；一旦标记为不可丢弃演示记录，迁移与兼容策略必须另开 change，不在本模块静默追加。
