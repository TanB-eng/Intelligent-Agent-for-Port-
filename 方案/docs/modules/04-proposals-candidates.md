# 04-proposals-candidates — 三方提案与候选生成

## 1. 模块目标

在冻结的 `ScenarioSnapshot` 上形成一个可独立调用、可持久化、可重复测试的“结构化提案 → 校验 → 冲突检测 → 候选策略枚举 → 引擎仿真 → Pareto 筛选 → 六槽位截断”子流程，为 Module 05 提供最多 6 个已验证可行的 `ResolutionOption`。本模块只负责候选形成，不负责对候选作接受、让步或最终选择。

## 2. 负责功能

- 通过 Module 00 结构化模型客户端并行收集港口、船公司、货主三份 `AgentProposal`；自动化测试使用确定性假模型。
- 对七类 `ProposalAction` 执行闭集、角色权限、快照实体、参数范围、额外字段和 `snapshot_hash` 校验；结构化输出错误允许一次定向修复。
- 保存三角色提案并形成 `ReferencePreferenceSet` 与 `preference_set_hash`。
- 以确定性规则生成 `Conflict`，区分泊位、岸桥、时间窗和偏好冲突。
- 枚举候选 `ResolvedPolicy`，按规范化策略去重，并仅通过 Module 02 公共引擎接口构造计划、仿真和校验哈希。
- 保存全部 `CandidateEvaluation`，删除硬约束不可行候选，对可行候选执行五指标 Pareto 筛选和六槽位共识保护截断。
- 形成并保存当前 `CandidateSet`；`ResolutionOption` 必须 `feasible=true`、计划非空、三哈希齐全。
- 提供 Module 05 可直接调用的 `ProposalService` 和 `CandidateService`，以及只读候选工作区查询。
- 提供提案卡、模型/引擎归因徽章、冲突矩阵和候选对比的纯展示组件及契约夹具。
- 通过 Module 03 `RunEventWriter` 追加阶段事件；事件 payload 只使用已发布契约，不复制自由思维链。

## 3. 明确不负责

- 不判断共同接受集合，不收集 `NegotiationResponse`，不调用协调者，不选择最终选项。
- 不生成、选择或应用 `Concession`，不进入第二轮，不实现最小遗憾兜底或不可行终止编排。
- 不启用 `POST /api/v1/runs` 的 `multi_agent` 策略，不替换 Module 03 `RunWorker`，不组装完整 LangGraph；这些由 Module 05 在消费本模块子流程时完成。
- 不新增 HTTP 路由，不扩展 Module 03 的 `RunDetail`，不实现 SSE、checkpoint、恢复或时延预算。
- 不挂载或接管 `/negotiation`；Module 05 负责组合本模块展示组件与其评价/选择组件并提供实时页面。
- 不实现真实模型录制回放、正式三臂评测、统计汇总、决策报告或演示材料。
- 不修改 Module 01 快照语义、Module 02 调度/指标/哈希算法、Module 03 表结构或运行状态机。

## 4. 用户旅程

Module 05 取得 Module 03 已冻结运行后调用本模块子流程：读取冻结快照 → 三方并行提交结构化提案 → 校验并对非法结构定向修复一次 → 保存三方参考偏好 → 确定性暴露冲突 → 枚举并仿真候选 → 删除不可行与被支配候选 → 六槽位截断为最多 6 个选项 → 返回候选工作区给后续评价和页面组合。Module 04 自身以服务级集成测试证明该旅程，不提前接管生产运行编排。

## 5. 前端页面/组件

拥有 `ProposalCards`、`ConflictMatrix`、`CandidateComparison` 及其模型/引擎归因子组件、类型、格式化函数、样式和 Vitest。组件只接收第 6 节 Module 04 类型，不自行计算业务指标、不解析错误文本、不硬编码演示数字。

本模块不拥有独立页面路由。Module 05 后续在 `/negotiation` 组合并挂载这些组件；Module 08 后续提供实时事件传输。Module 04 的关闭条件是组件对完整、空、加载和领域错误状态的契约夹具渲染测试通过，而不是实时浏览器联调。

## 6. 后端 API

不新增 HTTP 端点，不改变第 5 节运行 API。后端公共入口为 Python 服务契约：

- `ProposalService.collect_and_validate(run_id, snapshot) -> ReferencePreferenceSet`
- `ProposalService.get_workspace(run_id) -> ProposalCandidateWorkspace`
- `CandidateService.generate(run_id, snapshot, reference_preferences, round_index=1) -> CandidateSet`
- `CandidateService.get_current_set(run_id) -> CandidateSet | None`

Module 05 只依赖这些公开方法和第 6 节类型，不读取本模块表或内部 repository。

## 7. 服务/业务逻辑

- `ProposalService`：三角色并行调用、一次修复、持久化、参考偏好集和事件追加。
- `ProposalValidator`：七类动作的角色权限、实体、顺序完整性、参数边界、理由长度、来源引用和快照哈希校验。
- `ConflictDetector`：纯确定性冲突检测；同输入稳定排序并产生稳定 ID。
- `CandidatePolicyEnumerator`：按 architecture 第七节四个维度生成不超过 144 个原始组合并按 canonical policy 去重。
- `PreferenceScorer`：严格保留口径；比例保存 `RatioCount`，比较时交叉相乘，不使用浮点。
- `CandidateService`：调用 Module 02 公共纯函数、保存评估、Pareto 筛选、六槽位截断、形成当前集合并发布只读查询。

模型只产生受限提案；冲突、策略、计划、指标、Pareto 和截断均为确定性逻辑。

## 8. 本模块拥有的数据表/数据结构

唯一拥有以下 app.db 表及其 repository：

- `agent_proposals`
- `conflicts`
- `candidate_sets`
- `candidate_evaluations`
- `reference_preference_sets`

表以 `run_id` 引用 Module 03 的运行，但 Module 04 不写 `runs` 或 `run_events`。Module 04 通过 Module 03 发布的窄口径 `AppPersistenceGateway` 取得共享 engine/session 并参与既有单写者队列，只用它初始化和写入本模块五张表；运行事件仍只通过 `RunEventWriter` 写入。开发期按既有可重建 schema 策略建表，不引入 Alembic。

唯一拥有第 6 节中的 `ProposalAction` 七类判别联合、`AgentProposal`、`Conflict`、`CandidateEvaluation`、`ResolutionOption`、`CandidateSet`、`ReferencePreferenceSet`、`CandidateComparisonItem` 和 `ProposalCandidateWorkspace`。Module 05/06 类型不属于本模块。

## 9. 本模块拥有的文件和目录

- `server/app/modules/proposals_candidates/`
- `web/src/features/proposals_candidates/`
- `tests/unit/proposals_candidates/`
- `tests/integration/proposals_candidates/`
- `tests/smoke/proposals_candidates/`
- `tests/artifacts/candidate-pareto-sizes.json`

允许修改的共享治理文件仅为：

- `方案/docs/contracts/前后端对接文档.md` 第 6 节 Module 04 类型，以及第 5 节由 Module 03 继续拥有的 `AppPersistenceGateway` 说明。
- `方案/docs/modules/04-proposals-candidates.md`
- `方案/docs/architecture.md`
- `方案/docs/progress.md`
- `方案/docs/decisions.md`
- `openspec/changes/module-04-proposals-candidates/`

经用户选择方案 A 明确授权的跨所有权例外：只允许对 `server/app/modules/run_api_frontend/service.py` 和 `server/app/modules/run_api_frontend/router.py` 做发布 `AppPersistenceGateway` 所必需的最小适配；不得改变 Module 03 的 HTTP 行为、`runs`/`run_events` 表、FCFS 执行或状态机。若只改一个文件即可发布该端口，则不得修改另一个。

## 10. 公共契约

字段权威为《前后端对接文档》第 6 节中明确标为 Module 04 的类型。稳定规则包括：

- `ProposalAction` 仅七类且角色所有权固定；未知实体、越权、额外字段或越界参数使整份提案无效。
- `CandidateSet.options` 最多 6 个并按 `option_id` 排序；第一轮让步来源为空。
- `ResolutionOption` 只包含已验证可行的策略、计划、结果及一致的三哈希。
- `ReferencePreferenceSet` 包含三角色完整提案并按规范化动作生成哈希。
- Module 05/06/08/09 和前端只能消费这些类型及公开服务，不读取本模块内部表。

本模块消费第 3 节 `ScenarioSnapshot`/哈希、第 4 节 `ResolvedPolicy`/`RecoveryPlan`/`SimulationResult`/纯引擎函数和第 5 节 `RunService`/`RunEventWriter`/`AppPersistenceGateway`。`AppPersistenceGateway` 只提供共享 engine、session provider 和单写者 `submit` 能力；它不发布 Module 03 行模型或 repository，也不授权直接读写 `runs`/`run_events`。

## 11. 依赖的前序模块

- Module 00：结构化模型请求/响应、`ApiError`、配置与模块自动发现。
- Module 01：`ScenarioSnapshot`、实体目录、canonical JSON 哈希。
- Module 02：候选策略、调度、仿真、验证和三哈希公共纯函数。
- Module 03：运行存在性/冻结快照只读访问、`AppPersistenceGateway`、`RunEventWriter`。

依赖只指向 00–03；无反向调用和循环。Module 04 不导入前序模块未发布的行模型、表或私有函数。

## 12. 依赖本模块的后续模块

- Module 05 直接调用候选子流程、读取当前候选集并组合 `/negotiation` 页面。
- Module 06 读取冲突、动作和候选集以生成让步并触发重新生成。
- Module 08 包装本模块节点、事件和持久化结果以 checkpoint/SSE 恢复。
- Module 09 读取 `ReferencePreferenceSet`、候选评估和截断结果完成同源评测。

## 13. 错误和边界情况

- 模型超时、429 或服务不可用耗尽既定重试：返回可识别模型错误，由上层运行编排转换为 `paused`；本模块不直接改运行状态。
- 非 JSON、schema 非法、额外字段、未知实体、越权动作、错误角色、重复/缺失排序成员、越界窗口或岸桥数：定向修复一次，仍非法返回 `VALIDATION_ERROR`。
- 任一角色最终无有效动作：整份三方收集失败，不生成不完整 `ReferencePreferenceSet`。
- 快照哈希不匹配或运行不存在：拒绝处理，不读写候选表。
- 重复策略：在仿真前按规范化策略去重；稳定输入必须产生稳定顺序和 ID。
- 原始组合超过 144：视为实现不变量破坏；不得静默截断枚举维度。
- 可行 Pareto 集为空：返回空 `CandidateSet`/明确领域结果供 Module 06 处理，不伪造 `ResolutionOption`，也不调用评价。
- 比例分母为 0：该角色记为 `null`/N/A，不参与平衡最小值。
- 持久化中途失败：事务回滚，不发布部分 candidate set；已写提案保持可审计但不得标记集合完成。
- 任何直接访问 `RunRow`、`RunEventRow`、`runs` 或 `run_events` 的 Module 04 代码均为边界违规，即使技术上持有共享 session。

## 14. 测试方法

- 单元：七类动作与三角色权限、修复一次、稳定 ID/排序、冲突四类、144 上限、去重、Pareto、整数比例比较、六槽位和空集。
- 集成：使用 Module 01 主场景、Module 02 真引擎、Module 03 临时 app.db/单写入器和确定性假模型，证明完整子流程与事务持久化；不调用网络。
- 契约：Pydantic `extra=forbid`、第 6 节 schema、哈希与公开服务返回类型；验证不依赖 Module 05/06 类型。
- 持久化边界：静态扫描和集成测试证明 Module 04 只注册/写五张自有表，不导入 Module 03 行模型，不对 `runs`/`run_events` 发 SQL，运行事件只走 `RunEventWriter`。
- 前端：Vitest 覆盖完整/空/加载/错误、N/A、归因徽章和不硬编码业务值；组件不自行计算引擎指标。
- 消融：分别删除货主提案、改变港口泊位偏好、删除船公司时间窗，候选策略/计划/指标中至少一项产生可解释变化。
- 回归：30 个回归场景记录截断前 Pareto 集大小到受控 artifact；黄金测试保证主场景平衡候选在截断后存活。
- 累计 smoke：新增 `tests/smoke/proposals_candidates/` 的高价值服务路径，并运行 Module 00–04 全部后端 smoke、全量前端 Vitest、生产 build 和既有完整 Playwright；本模块不新增未挂载页面的 Playwright 用例。

最终验证（2026-07-19）：Module 00/01/02/03/04 unit+integration 分别为 16/53/126/14/29 passed，累计 backend smoke 6 passed；前端 12 files / 40 tests passed，production build 628 modules，完整 Playwright 7 passed。Module 02 golden oracle 5 passed，policy/plan/metrics 哈希保持 `d9ff3ffc58060f42b500e577e5a7af595e9c04240ef08c36850e7afbe510e584`、`07d3d28449a754fc730984aeac049be7bb2a6c1b33365e65db6c870850f24f89`、`a90350bb8cf6c708da02146075463d95fd790a87a05ce2d3a02a685b6bd44da8`。

## 15. 验收标准

- 三个角色只产生各自允许的动作；非法输出最多修复一次，仍非法时不产生候选。
- 主场景稳定生成至少一个 `Conflict` 和至少两个 `ResolutionOption`；候选的五项效率向量或三角色偏好向量至少一项不同。
- 每个正式 `ResolutionOption` 均 `feasible=true`、计划非空、三哈希齐全且与 Module 02 重放一致。
- 原始策略组合不超过 144，规范化去重、Pareto 与六槽位在同输入下逐字段稳定；最终最多 6 个、按 `option_id` 排序。
- 港口/船公司/货主偏好最优、平衡、最低损失和序位和槽位按规则保留；主场景平衡候选黄金断言通过。
- 三项机制消融均产生可解释变化，证明管道对提案敏感。
- Module 04 五张表只有本模块 repository 写入；对 `runs`/`run_events` 的交互分别通过 `RunService` 和 `RunEventWriter`，共享 gateway 不形成越权入口。
- 前端展示组件的契约夹具测试通过，且明确区分模型输出与引擎计算。
- Module 04 unit/integration/contract/smoke、全部前序累计 smoke、前端测试/build 和既有 Playwright 全部通过；Module 02 三个黄金哈希保持不变。
- 边界 diff 只包含第 9 节 owned paths、批准的治理/契约/OpenSpec 文件和方案 A 明确授权的最小 Module 03 端口适配。

## 16. 实施阶段摘要

OpenSpec change 固定为 `module-04-proposals-candidates`。OpenSpec tasks 为实施状态唯一权威，摘要阶段为：

1. 发布共享持久化网关与 Module 04 契约、模型夹具。
2. 实现提案模型、校验、持久化和参考偏好集。
3. 实现冲突、候选枚举、真引擎仿真、Pareto 与六槽位。
4. 实现纯展示组件、只读工作区和机制消融。
5. 运行模块、集成、累计 smoke、前端 build/Playwright 与边界审计。

模块大小门：本 change 只包含一个候选形成子流程、7 类动作、5 张表、6 个后端职责单元和 3 个前端展示单元；不含运行编排、共识、让步或实时传输。若实施中需要新增 HTTP endpoint、修改 Module 03 状态机、接管 `/negotiation`，或候选形成无法在一个 change 内完成验证，必须停止并重新切分，而不是扩大本 change。

实际规模为 Module 04 后端 11 个文件/1783 新增行、前端 8 个文件/265 新增行、unit/integration/smoke 测试 1112/255/31 新增行；仍保持一个服务级候选子流程和三个纯展示组件，未触发拆分门。

## 17. 当前状态

已完成。OpenSpec change `module-04-proposals-candidates` 已同步五份 delta specs，归档为 `2026-07-19-module-04-proposals-candidates`。主路径、三项消融、30 场景 Pareto artifact、累计 smoke、完整前端门禁和边界 diff 均已核验；唯一跨所有权生产改动为 D-039 授权的 `server/app/modules/run_api_frontend/service.py` 窄网关适配，`router.py` 未修改，未解释边界违规为 0。

## 18. 开放问题/后续事项

- 真实 DeepSeek 录制回放只做后续受控契约冒烟，不是本模块关闭条件。
- `multi_agent` 运行激活、完整单轮图和 `/negotiation` 挂载归 Module 05；SSE/恢复归 Module 08；正式重复评测归 Module 09。
- 方案 A 已按 D-039 落地；后续模块只能消费窄网关和公开服务，不得把共享 session 解释为 `runs`/`run_events` 访问授权。
