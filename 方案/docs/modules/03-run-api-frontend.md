# 03-run-api-frontend — 最小纵向切片

## 1. 模块目标

打通“选择场景 → 确认结构化覆盖 → 创建 FCFS 运行 → 持久化并异步执行 → 查询结果 → 查看港区态势、甘特图与指标”的首个可运行纵向切片。该切片验证 Module 00 平台、Module 01 快照和 Module 02 引擎可以经真实 HTTP、SQLite 与 React 页面闭环集成。

## 2. 负责功能

- 场景目录与模板查询 HTTP API；
- FCFS 运行创建、单活动运行守卫、状态迁移、结果/失败持久化与轮询查询；
- 追加式 `RunEvent` 写入及每运行严格递增 seq；
- 场景控制台、结构化覆盖表单、运行状态容器、港区态势总览、FCFS 甘特图和基础效率指标卡；
- 页面刷新后仅依赖 GET API 恢复运行与展示状态；
- Module 03 自有 unit/integration/smoke/E2E，以及完整前序累计 smoke 回归。

## 3. 明确不负责

- 不实现模型调用、提案、冲突、候选、共识、选择、让步、自然语言事件解析或三臂评测；
- 不执行 `single_agent`/`multi_agent`，这两个前向兼容请求值在对应模块接入前返回 `422 VALIDATION_ERROR`；
- 不实现 SSE、Last-Event-ID、checkpoint、恢复按钮、暂停恢复策略、55/85 秒预算或历史回放；Module 08 之前只轮询；
- 不修改 Module 00 应用入口/注册器/固定路由表，不修改 Module 01/02 内部实现，不建立场景数据库表；
- 不实现鉴权、分页场景目录、幂等 POST、WebSocket、任务队列、Redis/Celery、Alembic 或生产数据迁移；
- 不提前填充 `SelectedOption`、协调指标或未来协商 UI。

## 4. 用户旅程

操作者进入 `/scenarios` → 浏览按 ID 排序的预设/回归场景 → 查看场景模板和允许覆盖范围 → 显式确认封港时长、关闭泊位和可用岸桥数 → 以 FCFS 启动运行 → 页面轮询运行详情 → 自动跳转或链接至 `/overview` → 查看泊位/船舶/货物态势、恢复甘特图、可行性和整数效率指标。刷新任一页面后，前端用 `run_id` 重新 GET，不依赖内存态恢复。

## 5. 前端页面/组件

- `/scenarios` / `scenario-console`：场景列表、模板详情、覆盖表单、固定 FCFS 策略提示、启动按钮、409/422/404 错误分支、最近运行入口；
- `/overview` / `port-overview`：运行状态、场景/快照摘要、泊位与岸桥态势、船舶恢复甘特图、货物批次完成状态、效率指标卡、不可行/失败空态；
- 模块内 API client、契约类型、轮询 hook 与纯展示转换函数；
- 通过 Module 00 `routeDescriptors` 自动发现注册两个挂载点，不直接修改应用壳。

前端只展示 API 返回的场景、计划和指标；紧急货分母为0时显示 N/A；可行结果显示“约束校验通过”，不可行结果不渲染虚假甘特计划；模拟金额明确标注为合成场景估算。

## 6. 后端 API

模块拥有并通过唯一 `ROUTER_DESCRIPTOR` 注册：

- `GET /api/v1/scenarios`；
- `GET /api/v1/scenarios/{scenario_id}`；
- `POST /api/v1/runs`；
- `GET /api/v1/runs`；
- `GET /api/v1/runs/{run_id}`。

字段、状态码、排序与错误信封以《前后端对接文档》第5节为准。POST 在快照冻结和 queued 记录持久化成功后返回 `202`；后台任务再执行 FCFS。GET 无副作用。

## 7. 服务/业务逻辑

- `RunService`：创建/查询运行、校验阶段性策略支持、冻结快照、维护状态与 active slot、调度 FCFS worker；
- `RunEventWriter`：通过单写入队列原子追加事件并分配 `(run_id, seq)`；
- 单写入队列：串行化 `app.db` 的建表、运行、事件与最终结果写入；写请求等待提交确认，查询使用独立只读 session；
- FCFS 适配器：只调用 Module 02 公共 `build_fcfs_policy → build_schedule → simulate`，不复制引擎规则；
- 状态路径：`queued/freeze_snapshot → running/calculate_baseline → completed/finalize_run`；未捕获后台异常写入 `failed/finalize_run` 与安全 `INTERNAL_ERROR`，业务不可行写为 `completed + feasible=false`；
- 其他模块只能通过 `RunService` 更新运行，通过 `RunEventWriter.append()` 写事件，不得直接访问表或 writer queue。

## 8. 本模块拥有的数据表/数据结构

唯一拥有两个 SQLite 表及其 read models：

- `runs`：`run_id`、`scenario_id`、`strategy`、`reference_preference_set_id`、`status`、`stage`、`feasible`、`selection_mode`、`degraded`、`active_slot`、`snapshot_json`、`result_json`、`pause_reason`、`failure_json`、`replay_mode`、`created_at`、`updated_at`；
- `run_events`：`run_id`、`seq`、`stage`、`event_type`、`summary`、`payload_json`、`created_at`，以 `(run_id, seq)` 唯一并外键关联 runs；
- 运行最终结果保存在 `runs.result_json`，不新增第三张结果表；
- `runs.snapshot_json` 是 Module 01 `ScenarioSnapshot` 的不可变副本，字段语义与哈希所有权不转移；
- `active_slot` 在 queued/running/paused 时为1、completed/failed 时为 null，并对非 null 值唯一，确保跨请求竞争时最多一个活动运行。

开发期 schema 可重建，不引入 Alembic；已有不可丢弃运行记录出现后，迁移策略必须另开 change。

## 9. 本模块拥有的文件和目录

唯一拥有：

- `server/app/modules/run_api_frontend/`；
- `web/src/features/run_api_frontend/`；
- `tests/unit/run_api_frontend/`；
- `tests/integration/run_api_frontend/`；
- `tests/smoke/run_api_frontend/`；
- `web/tests/smoke/run_api_frontend/`。

受控共享文件（所有权仍归 Module 00，只有批准 tasks 可修改）：

- `server/pyproject.toml`、`server/uv.lock`：仅加入 SQLAlchemy/aiosqlite 并机械更新锁；
- `web/package.json`、`web/package-lock.json`：仅加入 ECharts 并机械更新锁；
- `方案/docs/contracts/前后端对接文档.md`、本模块章程、必要的全局记忆文档和 `openspec/changes/module-03-run-api-frontend/`。

最终验证另含一项用户于2026-07-19明确授权的跨所有权例外：`web/tests/smoke/project_setup/routes.spec.ts` 只将 `/scenarios`、`/overview` 的 `mounted` 置 true，并按 D-038 统一断言壳层 heading、平台主导航和 fallback 可见性；未修改任何其他 Module 00 文件，也未在该 smoke 重复 Module 03 业务断言。

最终生产文件为后端 `models.py`、`errors.py`、`persistence.py`、`writer.py`、`read_models.py`、`runner.py`、`service.py`、`router.py` 与显式导出的 `__init__.py`；前端为 `types.ts`、`api.ts`、`ScenarioConsole.tsx`、`useRunPolling.ts`、`RunGantt.tsx`、`MetricCards.tsx`、`PortOverview.tsx`、`routes.tsx` 与 `module.css`。测试全部位于本节声明的四个 Module 03 测试目录或前述授权例外。

禁止修改 Module 00 入口/注册器、Module 01/02 生产文件或其他模块测试。

## 10. 公共契约

拥有《前后端对接文档》第5节运行 API（Source Contract Version 1.1），包括 `ScenarioTemplateView`、`CreateRunRequest/Response`、`RunSummary/Detail`、`RunEvent`、阶段性策略门和 active slot 持久化不变量。

公开后端服务：

- `RunService`：创建、查询和状态迁移运行；后续模块通过显式方法提交其拥有的结果，不接收任意 SQL/任意字段 patch；
- `RunEventWriter.append(run_id, stage, event_type, summary, payload)`：返回已提交且 seq 已分配的 `RunEvent`；
- 只读 Run API：供 web 和 Module 04–10 查询，不暴露 ORM entity 或数据库 session。

Module 03 对 FCFS 运行固定 `selection_mode="fcfs"`、`selected_option=null`、`degraded=false`、`replay_mode=false`。

## 11. 依赖的前序模块

仅有三条直接、单向依赖，均指向前序模块公开契约：

- Module 00：`ApiError`、`RouterDescriptor`、`RouteDescriptor`、FastAPI/React 平台壳；
- Module 01：`ScenarioService`、`ScenarioSummary`、`ScenarioOverrides`、`ScenarioSnapshot`；
- Module 02：`build_fcfs_policy`、`build_schedule`、`simulate` 及 `SimulationResult`。

不读取前序模块表，不导入其测试夹具，不把传递依赖视为内部接口；依赖图为 `00/01/02 → 03`，无反向边和环。

## 12. 依赖本模块的后续模块

- Module 04/05/06：经 `RunService` 和 `RunEventWriter` 附加提案、候选、选择、让步阶段；
- Module 07：在创建运行前提供解析建议，但仍由用户显式提交结构化 overrides；
- Module 08：读取持久事件并提供 SSE，扩展 checkpoint/恢复/暂停语义；
- Module 09：复用只读运行记录和结果用于评测汇总；
- Module 10：消费两个 UI 挂载点与稳定运行 API 完成演示。

后续模块不得直接改 `runs`/`run_events` 或复用 Module 03 内部 ORM/session。

## 13. 错误和边界情况

- 未知场景/运行：`404 NOT_FOUND`；非法覆盖、未知/额外字段、Module 03 阶段请求非 FCFS：`422 VALIDATION_ERROR`；
- queued/running/paused 已占 active slot：`409 RUN_ALREADY_ACTIVE`，客户端不得自动重试 POST；
- 两个并发 POST 必须由数据库唯一约束和事务转换为一个202、一个409，而不是产生两个活动运行；
- 后台引擎/持久化异常：运行进入 failed，保存安全错误对象和 trace_id，不暴露堆栈；已接受的 POST 不改写为同步500；
- `feasible=false`：运行 completed、result 存在但 plan/metrics/hash 为 null，前端显示不可行原因且不绘甘特图；
- urgent_total_teu=0：比例显示 N/A；空列表、无运行、轮询暂时失败均有稳定空态/重试入口；
- 刷新、路由直达和前端内存丢失：仅凭 URL/run_id 与 GET 恢复；轮询卸载时取消，不产生重复 POST；
- RunEvent summary ≤200字、不含密钥/提示词/思维链，payload 只使用已发布契约；seq 从1开始严格递增；
- app.db 不可写或 JSON 损坏属于系统错误；Module 03 不静默重建有记录数据库。

## 14. 测试方法

- 后端 unit：契约 extra-forbid、read-model 映射、状态机、active slot、事件 seq、错误映射、FCFS 适配器调用边界；
- 后端 integration：临时 SQLite 建表、202/404/409/422、并发 POST、排序/分页、queued→running→completed/failed、可行/不可行、刷新式 GET、数据库持久化与重新创建 service 后读取；
- 前端 Vitest：API 类型/错误码分支、覆盖表单边界、轮询清理、N/A、不可行/失败空态、甘特转换与“数字来自 API”；
- Playwright：从 competition-main 场景启动 FCFS，轮询到完成，刷新后在 `/overview` 恢复并校验甘特/指标；另测重复启动409和不可行无甘特；
- 契约/黄金：API result 与 Module 02 `competition-main@1.0.0` 固定 plan/metrics/hash 逐字段一致，不在测试中动态生成期望摘要；
- 边界：从实施起点运行 diff，只允许第9节 owned paths、四个受控依赖文件、批准的契约/全局文档和 OpenSpec 元数据。

## 15. 验收标准

- 场景列表/详情、创建/列表/详情五个 API 完整匹配第5节，错误均为 `ApiError`；
- competition-main 默认覆盖通过真实 HTTP 完成 FCFS，持久结果与 Module 02 黄金 plan/metrics/hash 一致；
- 并发创建最多一个活动运行，活动状态释放后可创建下一运行；
- `runs`/`run_events` 是 app.db 中仅有的 Module 03 业务表，其他模块无需且不能直接写表；
- 事件严格先入库、每运行 seq 从1递增，后续 Module 08 可直接读取并推送；
- `/scenarios` 与 `/overview` 由 Module 03 descriptor 提供，所有数字来自 API，刷新后可恢复；
- 可行、不可行、失败、无紧急货 N/A 和重复启动均有可验证 UI；
- Module 03 unit/integration/frontend/Playwright 测试与完整累计 smoke 套件通过；边界 diff 无未解释越界；
- proposal/spec/design/tasks 与实现一致，change 及全库严格 OpenSpec 校验均通过。

## 16. 实施阶段摘要

OpenSpec change：`module-03-run-api-frontend`，已归档为 `openspec/changes/archive/2026-07-19-module-03-run-api-frontend/`。阶段仅作摘要，tasks 为权威：审批与基线 → 契约/TDD → SQLite 单写入与服务 → API/后台 FCFS → 场景控制台 → 态势/甘特/指标 → integration/E2E/cumulative smoke → 边界、verify、文档与归档。

回滚：在下游模块采用前，可删除 Module 03 自有包/测试和新增依赖，并重建开发期 app.db；不修改 Module 01 场景或 Module 02 哈希。已有不可丢弃运行记录后不得用此回滚方式，必须另开迁移 change。

## 17. 当前状态

已完成、验证、同步并归档。显式 change `module-03-run-api-frontend` 的73/73 tasks全部完成，三份delta specs已同步为稳定`scenario-run-api`、`run-lifecycle-persistence`、`fcfs-run-frontend`，归档路径为`openspec/changes/archive/2026-07-19-module-03-run-api-frontend/`。五个HTTP API、两表SQLite单写入边界、异步FCFS lifecycle、两个React挂载点及累计smoke已落地。最终fresh gates：Module 03/受影响后端19 passed，Module 00/01/02分别16/53/126 passed，累计backend smoke 5 passed，frontend 35 passed，production build通过，完整Playwright 7 passed；归档后全库严格OpenSpec 13/13通过且active changes为空。边界diff除六个owned目录、四个批准清单/锁、批准文档/OpenSpec归档/稳定spec外，仅有D-038授权的一个Module 00 smoke文件；无未解释越界。既有两项superpowers文档删除和`.codegraph/daemon.pid`、`HANDOFF.md`、`UI效果图/`仍未暂存、未修改。

## 18. 开放问题/后续事项

当前无阻塞性开放问题。Module 08 仍负责 SSE、checkpoint、暂停恢复与历史回放；Module 03 不恢复进程中断前遗留的 queued/running 工作，只保证记录持久可见并继续占据 active slot。ECharts 使当前生产 bundle 超过 Vite 默认500 kB提示线，但类型检查和构建成功；代码拆分属于后续性能工作，不改变本模块验收或公共契约。

模块规模门结论：通过。该模块只有一个业务目标和一条可独立验收的纵向旅程；拥有两个后端服务、两个表、两个前端挂载点和五个 API，直接依赖仅00/01/02，无循环，可用临时 SQLite 与真实前序公共 API 独立测试。SSE/恢复、智能体策略、候选/共识和评测已全部留给后续模块，因此规模适合一个连贯 OpenSpec change；若实施中必须引入第三种运行编排或修改前序模块内部接口，立即停止并拆分新 change。
