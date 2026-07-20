# 06-concessions-fallback — 让步、第二轮与不可行分支

## 1. 模块目标

在 Module 05 已发布的单轮子图之后，完成唯一一条确定性的两轮协调组合路径：第一轮无共识或候选为空时生成并原子应用有限让步，调用 Module 04 重新生成候选，执行第二轮评价；第二轮仍无共识时调用 Module 05 的既有最小遗憾兜底，仍无候选时返回业务不可行。模块不改变硬约束、兜底排序或原始参考偏好口径。

## 2. 负责功能

- 依据当前 `Conflict` 和原始 `ProposalAction` 生成五类闭集 `Concession`，只向冲突动作所有者提供可选项。
- 收集第一轮 `NegotiationResponse.selected_concession_id`；第一轮候选为空时，改用独立 `ConcessionChoice`，不得调用空候选评价模型。
- 对一轮内全部选择做整批校验；同动作多让步、未知/过期让步、越权选择、紧急医疗保护、重复让步或非单向放宽使整批失败。
- 在一个 `AppPersistenceGateway.submit` 事务内写入成功批次；失败批次不产生部分写入。
- 保留原始 `ReferencePreferenceSet` 用于严格偏好评分，另以应用后的有效动作调用 Module 04 重生成；新集合使用全新 `candidate_set_id`/`option_id`，携带旧集合和让步 lineage。
- 编排第一轮、让步、重生成、空集合复检、第二轮、共识选择、Module 05 兜底和 `completed + feasible=false` 全部分支。
- 记录 `predicted_effect` 与重新仿真后的 `realized_effect`，展示旧候选 `superseded`、让步前后对比和不可行诊断。
- 作为后续模块可组合的 `TwoRoundCoordinationGraph` 发布完整 Module 06 结果，不新增 HTTP 路由。

## 3. 明确不负责

- 不重新实现提案收集、冲突检测、候选枚举/Pareto/六槽位截断、调度、仿真或哈希；这些仍归 Module 02/04。
- 不重新实现三方评价、共识交集、协调选择、重放、`CoordinationOutcome` 或最小遗憾排序；这些仍归 Module 05。
- 不修改原始 `ReferencePreferenceSet`，不把主动让步计入严格偏好保留，不恢复已放宽动作。
- 不直接读写 `runs`、`run_events`、Module 04 五张表或 Module 05 三张表；运行和事件写入只经 `RunService`/`RunEventWriter`，其他写入只经所有者服务。
- 不新增 HTTP endpoint，不实现 SSE、checkpoint、暂停恢复、55/85 秒预算或历史回放；这些归 Module 08。
- 不实现单智能体臂、三臂评测、真实模型消融、部署或演示材料。

## 4. 用户旅程

第一轮产生共同接受集合时直接结束；否则系统展示由引擎生成的有限让步。受影响角色每人最多选择一个，系统整批校验并原子提交后生成全新候选集，旧候选保留为灰显审计记录。第二轮只评价新集合：有共识则选择，无共识则调用已发布兜底；新集合仍为空则展示不可行原因且不生成计划。

第一轮候选本来为空时，系统跳过接受/拒绝评价，仅请求可放宽动作所有者选择让步；无可用/无选中让步或重生成仍为空时直接业务不可行。

## 5. 前端页面/组件

本模块拥有 `web/src/features/concessions_fallback/` 中的让步节点、选择摘要、引擎预估/重算结果对比、旧候选集合 ID 失效标记和不可行诊断组件。Module 06 接管既有 `/negotiation` 与 `/reports` 的最终组合 provider，复用 Module 05 时间线/报告组件；RunDetail 未发布完整 Module 04 工作区，因此 Module 06 保持 Module 04 候选组件所有权且不伪造候选卡片，只展示已发布的来源/结果集合 ID。Module 05 保留组件所有权但不再单独发布同一挂载描述符。D-038 的两个挂载状态已为 `mounted=true`，本模块不再修改平台 smoke。

## 6. 后端 API

不新增或删除 HTTP 路由。`POST /api/v1/runs` 的 `multi_agent` 策略由 Module 06 的高优先级 executor 接管，外部请求形状不变；`GET /api/v1/runs/{run_id}` 继续由 Module 03 组合公开 read model。业务不可行仍为终态 `completed`、`feasible=false`、`selected_option=null`、`plan=null`，不是 `failed`。

## 7. 服务/业务逻辑

- `ConcessionService`：生成、读取、选择校验、幂等/重复防护和原子应用 Module 06 自有让步记录。
- `ConcessionBatchValidator`：纯函数整批规则；不得通过排序吞掉冲突项。
- `TwoRoundCoordinationGraph`：组合 `SingleRoundSubgraph.run(round_index=1|2, fallback_on_no_consensus=false)`、Module 04 `CandidateService.regenerate_after_concessions(...)` 和 Module 05 `DeterministicFallback.select(...)`。
- Module 03 策略执行器注册采用显式整数优先级；Module 05 注册基础单轮 executor，Module 06 注册更高优先级两轮 executor，选择与导入顺序无关且不得形成前序模块反向依赖。
- 第二轮不生成新让步，不允许再次重生成；所有路径最多应用一个成功批次并最多创建一个第二轮候选集。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `concessions` 表以及 `Concession`、`ConcessionChoice`、`ConcessionBatchResult`、`TwoRoundCoordinationResult`。`concessions` 至少保存 `concession_id`、`run_id`、`candidate_set_id`、`conflict_id`、`owner_agent`、`target_action_id`、`patch_type`、`patch_json`、`predicted_effect_json`、选择/应用状态、`realized_effect_json` 和审计时间；同一运行中的成功应用动作必须唯一。

`ConcessionChoice` 与组合结果可以是瞬态/公开 read model，不新增第二张业务表。Module 06 不拥有 `AgentProposal`、`ReferencePreferenceSet`、`CandidateSet`、`NegotiationResponse`、`SelectedOption`、`CoordinationOutcome`、`RunEvent` 或运行最终结果。

## 9. 本模块拥有的文件和目录

常规 owned paths：

- `server/app/modules/concessions_fallback/`
- `web/src/features/concessions_fallback/`
- `tests/unit/concessions_fallback/`
- `tests/integration/concessions_fallback/`
- `tests/smoke/concessions_fallback/`
- `web/tests/smoke/concessions_fallback/`

规划中的最小跨所有权兼容边缘（实施仍须本 change 的人工批准，且不得扩展到相邻内部实现）：

- `server/app/modules/run_api_frontend/models.py`、`read_models.py`、`service.py`：通用策略 executor 优先级注册及经 Module 06 公共 read bundle 组合 `RunDetail`，不改变 HTTP 路径、表或状态机。
- `server/app/modules/proposals_candidates/candidate_service.py`、`persistence.py` 与其直接契约测试：发布首轮诊断/保留原始评分口径的让步后重生成方法，并允许同一运行第二轮复用完全相同的确定性冲突记录。
- `server/app/modules/consensus_selection/__init__.py`、`models.py`、`service.py`、`selection.py`、`persistence.py`、`workflow.py`、`router.py` 与其直接契约测试：允许两个候选集分别持久化评价、发布服务构造/read bundle、共享最终选择、传入让步计数、收紧 `round_index` 闭集并登记基础 executor 优先级；不得改兜底算法。
- `web/src/features/consensus_selection/routes.tsx`、`routes.test.tsx`：移交同一挂载的最终组合 provider；Module 05 页面/组件保持可复用。
- `方案/docs/contracts/前后端对接文档.md`、本模块章程及必要的 `architecture.md`、`progress.md`、`decisions.md`。
- `openspec/changes/module-06-concessions-fallback/`。

## 10. 公共契约

本模块拥有《前后端对接文档》第6节的 Module 06 类型和 `TwoRoundCoordinationGraph` 组合语义。直接消费：

- 第5节 `RunService`、`RunEventWriter`、`AppPersistenceGateway` 与策略 executor 注册契约；
- Module 04 包根 D-041 `create_candidate_runtime(...)` 返回的 `CandidateService`，只调用公开工作区、首轮诊断生成与让步后重生成方法；
- Module 05 包根 `create_consensus_service(...)`、`ConsensusService`、`SingleRoundSubgraph`、`DeterministicFallback`、`SelectedOption` 和 `CoordinationOutcome` 公共契约；
- 经上述契约传递的 Module 01/02 值类型，不导入其模块内部实现。

Module 04 的 `generate_with_diagnostic(...)` 为第一轮空集合返回确定性不可行 `SimulationResult`；重生成必须把原始 `ReferencePreferenceSet` 用于严格偏好评分，把有效动作只用于冲突/枚举，并返回新集合或确定性的不可行 `SimulationResult`。Module 05 必须按 `(run_id, candidate_set_id, agent_role)` 保存两轮响应，公共列表按 `(round_index, agent_role)` 排序。

## 11. 依赖的前序模块

直接单向依赖仅为 Module 00、03、04、05，编号均小于06且无循环：00 提供平台注册/错误基础；03 提供运行、事件和持久化网关；04 提供提案/冲突/候选 runtime；05 提供单轮评价、选择、重放、协调结果和兜底。Module 01/02 仅通过上述公共值类型传递，不新增直接内部依赖。

## 12. 依赖本模块的后续模块

Module 08 包装 `TwoRoundCoordinationGraph` 的 checkpoint、恢复、SSE 和时延预算；Module 09 调用完整多智能体臂并读取让步/协调结果；Module 10 使用让步与不可行演示路径。后续消费者只能使用第6节契约与本模块包根公开接口。

## 13. 错误和边界情况

- 同一 `target_action_id` 被多个选择命中：`CONCESSION_BATCH_CONFLICT`，整批不写。
- 让步不属于当前角色、冲突或候选集，或引用未知/过期 ID：领域校验失败；旧候选保持 `409 STALE_CANDIDATE_SET` 语义。
- 取消紧急医疗保护、非单向放宽、恢复已让步动作、同动作重复应用：拒绝且不部分提交。
- 第二轮选择让步或尝试再次重生成：`SECOND_ROUND_CONCESSION_FORBIDDEN`。
- 第一轮空候选不得调用选项评价；无可放宽动作或无人选择时业务不可行。
- 应用成功但重生成仍空：返回确定性不可行结果；不得调用兜底选择空集合。
- 第二轮非空但无共识：只调用 Module 05 既有兜底并保留全部异议。
- 数据库/哈希/重放完整性故障仍为 `failed`；业务无解为 `completed + feasible=false`。

## 14. 测试方法

- 单元：五类 patch、所有权/冲突绑定、紧急保护、单向性、每角色一项、每动作每运行一次、第二轮禁止、整批原子性和稳定排序。
- Module 04 受影响契约：原始参考偏好评分不变，有效动作驱动重生成，新旧 lineage 与全新 ID，空集合带不可行结果。
- Module 05 受影响契约：两轮响应独立保存/读取，`round_index` 仅1或2，第二轮无共识复用同一兜底排序。
- 编排集成：第一轮直接共识；非空无共识→让步→第二轮共识；非空无共识→无人让步→直接兜底；空→让步→非空；空→无让步/仍空→不可行；第二轮无共识→兜底。
- 持久化集成：成功批次单次 `submit`，失败零写入；不得触碰 Module 03/04/05 表。
- 前端：预估/重算标签、superseded 灰显、不可行 `plan=null`、组合页面仍保留 Module 05 时间线/报告。
- 累计 smoke：新增 Module 06 后端核心路径与 Playwright 让步/不可行路径，完成前全跑 Module 00–06 backend smoke、完整 Vitest/build/Playwright 和 Module 02 golden oracle。

## 15. 验收标准

- 同一动作多让步使整批失败且数据库无部分写入；成功批次仅一次事务提交。
- 原始 `ReferencePreferenceSet` 与 `preference_set_hash` 不变；主动让步不计入严格偏好保留。
- 重生成使用新 `candidate_set_id` 与全新 `option_id`，记录 `supersedes_candidate_set_id` 和全部已应用 `concession_id`，旧集合只读保留。
- 第一轮和重生成后都执行空候选门；空集合从不进入评价或兜底。
- 第二轮最多一次且必终止；无共识严格调用 Module 05 既有排序，不复制算法。
- 不可行运行以 `completed + feasible=false`、`selected_option=null`、`plan=null` 结束并展示确定性诊断。
- 比赛主场景至少一个动作经让步发生变化；四个已登记不可行回归场景在显式关闭全部已发布泊位的硬不可行覆盖下稳定走不可行分支；船公司让步消融能改变至少一个候选/结果。回归 manifest 的默认 `infeasible` 仅锁定 FCFS 意图，不等价于 Module 04 全候选为空。
- 无新增 HTTP 路由、无前序模块反向依赖、无直接访问其他模块表，边界 diff 无未授权路径。

## 16. 实施阶段摘要

OpenSpec change：`module-06-concessions-fallback`。阶段：公共边缘契约与兼容适配 → 让步类型/表/校验 → 原子应用与重生成 lineage → 两轮组合图/运行接管 → 组合 UI/不可行诊断 → 模块与累计回归。OpenSpec `tasks.md` 是实施状态唯一权威。

## 17. 当前状态

实施、验证、spec sync 与归档完成。OpenSpec change `module-06-concessions-fallback` 的63项任务已全部执行，归档路径为 `openspec/changes/archive/2026-07-20-module-06-concessions-fallback/`；按任务组提交 `b0d7e81`、`20e3693`、`b522e61`、`dec5f69`、`50eb834`、`7b8fc03`。最终实现拥有一张 `concessions` 表、一个有界两轮图、priority6 runtime、两个稳定前端组合 descriptor，且无新 HTTP 路由/依赖/兜底算法。

最终验证：Module 00–06 unit 分别11/48/116/14/28/20/21，integration 分别5/5/10/3/3/7/9；累计 backend smoke 11；Module 02 golden 5；frontend Vitest 17 files/55 tests；build 2081 modules；完整 Playwright 11。CodeGraph 238 files/2,500 nodes/5,226 edges 且索引最新。边界起点 `907c354` 的实现 diff 全部属于本节 owned paths、批准的兼容边缘、契约/OpenSpec/全局文档；仅两项既有 `方案/docs/superpowers/*` 删除继续排除。

## 18. 开放问题/后续事项

无未决产品问题。55/85 秒预算、checkpoint 与恢复仍仅由 Module 08 包装本模块公开图，不写入 Module 06 业务节点。下一模块不得在本上下文启动；Module 07 必须从最新全局文档与其自有章程另开上下文。
