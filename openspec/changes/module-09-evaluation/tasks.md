## 1. 评分器与单智能体臂

- [x] 1.1 在用户批准 tasks 后记录实施起点、创建/切换 `codex/module-09-evaluation`，确认仅保留既有两项 superpowers 删除及 `.codegraph/daemon.pid`、`HANDOFF.md`、`UI效果图/`、根 `node_modules/`，并分别运行 Module 00–08 unit/integration、累计 backend smoke、Module 02 golden、全量 Vitest/build/Playwright 基线。
- [x] 1.2 在 `server/app/modules/evaluation/` 建立闭集 Module 09 models，覆盖批次、70个策略运行引用、90个评分观察、严格计数、精确统计、费用/模型审计、报告和错误/排除枚举；拒绝未知字段且不增加依赖。
- [x] 1.3 在 `tests/unit/evaluation/` 先写七类动作×保留/让步或放宽/兜底覆盖的人工黄金用例，显式覆盖窗口/截止/延误边界等号、零有效动作 N/A 和整数交叉相乘。
- [x] 1.4 实现 Module 09 `PreferenceScorer`，只消费公共 `ReferencePreferenceSet`、`ResolvedPolicy`、`RecoveryPlan`、让步/异议值，使 1.3 黄金用例通过且不导入 Module 04 内部 scorer/repository/row。
- [x] 1.5 为 `SingleAgentArm` 先写失败测试：同源 workspace/reference 输入、只允许当前 `option_id`、至多一次定向修复、不得调用共识/协调/让步/兜底、选择后角色评价不可改方案。
- [x] 1.6 实现单智能体一次结构化选择、Module 02 重放验证和三角色只读事后评价，把评价证据返回 Module 09 持久化而不写 Module 05 negotiation 表。
- [x] 1.7 增加单智能体非法 option、修复仍非法、空候选、不可行、哈希重放失败和角色评价局部失败测试，锁定必需观察不完整时失败发布而非替换方案。
- [x] 1.8 增加静态边界测试，拒绝 Module 09 导入 Module 03–08 persistence/repository/SQLAlchemy row/internal graph node，并确认本组没有生产/测试路径超出章程第9节。

## 2. CLI、费用门与 D-046 受控端口

- [x] 2.1 在 `tests/unit/run_api_frontend/test_service.py`、`test_persistence.py` 和 `tests/integration/run_api_frontend/test_run_api.py` 先写 `EvaluationRunPort` 失败/兼容测试：本地运行全状态 `active_slot=null`、最大两个并行不占 HTTP slot、reference 仅 null→ID/同ID幂等、非法转换回滚、五个 HTTP API/OpenAPI/202/409 断言不变。
- [x] 2.2 仅修改获批的 `server/app/modules/run_api_frontend/service.py`、`writer.py`，实现本地 create/mark_running/bind/complete/fail owner port；不修改 persistence/models/router/worker，不新增 endpoint、列、表或任意 session/SQL 出口。
- [x] 2.3 运行 Module 03 全部 unit/integration 与既有 smoke，证明普通 HTTP queued/running/paused 仍唯一 `active_slot=1`、终态释放 slot、评测运行不进入 worker 且 D-037/D-045 行为不变。
- [x] 2.4 先在 `tests/unit/proposals_candidates/test_candidate_service.py` 为获批 D-046 附录增加存在/缺失和 zero-mutation 失败测试，再实现 `CandidateService.get_reference_set(id)` 纯读委托；随后在 `tests/unit/concessions_fallback/test_runtime.py` 增加旧调用完整字节 fixture 和注入测试，覆盖默认 `reference=None, repeat_index=0` 的请求/ID/事件/持久化/read bundle 完全一致、有效注入不重复提案、scenario/snapshot/run/repeat/persisted-value 不匹配零后续写。
- [x] 2.5 仅修改获批的 `server/app/modules/concessions_fallback/runtime.py`，添加可选参考集/repeat 参数并复用现有图；不得修改 graph、候选、评价、让步、兜底、重放或包外文件，使 2.4 与 Module 06 全套测试通过。
- [x] 2.6 在 `tests/unit/reliability/test_runner.py` 先写加法入口测试，覆盖 `run_evaluation` 转发同源上下文、checkpoint/预算/脱敏 audit 复用、现有 `__call__(run_id,snapshot)` 签名与行为不变、router 私有单例不被读取。
- [x] 2.7 仅修改获批的 `server/app/modules/reliability/runner.py`、`__init__.py`，抽取共享可靠执行路径并导出加法式评测入口；不得修改 `reliability/router.py`、`test_router.py`，使 Module 08 unit/integration/restart/smoke 继续通过。
- [x] 2.8 在 `tests/unit/evaluation/` 为纯 `CostEstimator` 和 CLI 写 preflight 测试，固定10场景、70运行构成、最大模型调用/token/费用上限，并用构造器与 transport 双 spy 证明真实模式无 `--confirm-cost` 时退出码2、零运行、零真实 client、零模型调用。
- [x] 2.9 实现本地 CLI 配置解析、费用预览、`--confirm-cost` 硬门、并发参数上限2和闭集 fake/real 模式；不注册远程启动 API，不接受大于2并发，不读取/记录密钥值。
- [x] 2.10 实现假模型零费用 adapter，使其无确认标志也可完成调用路径但绝不构造网络 transport；增加网络禁用测试和 `estimated/actual external cost=0` 断言。
- [x] 2.11 实现真实模式凭据前置检查：确认费用后若无非空 `LLM_API_KEY`，在运行/调用前输出并记录 skipped/not-run，不回退为假模型冒充真实结果；增加环境变量缺失/空值测试。

## 3. 假模型三臂评测、统计与审计

- [x] 3.1 在 `server/app/modules/evaluation/` 定义 Module 09 自有 `evaluation_runs`、`evaluation_results`、`evaluation_reports` metadata/repository，通过 `AppPersistenceGateway.submit` 初始化和写入；为唯一键、原子回滚、重启读取和不触碰前序表先写 unit/integration 测试。
- [x] 3.2 实现评测配置规范化与 `evaluation_config_hash`，排除密钥/绝对路径，固定10个场景、FCFS1/单3/多3和 prompt/engine/metrics/model/cost 假设；增加相同配置稳定哈希与语义变化改变哈希测试。
- [x] 3.3 实现每场景只冻结一次快照、每 repeat 先创建 multi owner run并收集唯一参考集、幂等绑定 reference ID、再创建 paired single run的 source preparation；测试每组恰一份 reference 且提案只调用一次。
- [x] 3.4 实现每场景一次 FCFS owner run和三个 repeat-specific 严格评分观察；测试一个 FCFS run ID 被三条观察合法引用但 distinct run 统计只计一次。
- [x] 3.5 实现 `EvaluationRunner` 的10场景任务图与 `asyncio` semaphore(2)，接入 FCFS、SingleAgentArm、Module 08 `run_evaluation`，并用活动计数器证明任何时刻不超过两个策略执行且完成顺序不改变 pairing key。
- [x] 3.6 用固定假模型完成10场景全流程集成测试，断言10个FCFS+30个single+30个multi=70个不同 owner run ID、90个唯一评分观察、所有运行/事件/候选/协商/让步/checkpoint写入均来自其所有者服务。
- [x] 3.7 增加 `preference_set_hash`、`snapshot_hash`、engine version、metrics version 故障注入，断言任一三臂 source group 混杂即 batch failed、原因可追溯且无 completed report。
- [x] 3.8 增加缺失/重复策略 run、缺失观察、单臂局部失败、模型版本混杂、不可行有效样本、零分母 N/A 测试，锁定 closed exclusion reason 且不得静默缩样本或发布不完整报告。
- [x] 3.9 先写 exact statistics 测试：n=3 有理数排序取第1/2/3值为q1/median/q3、同组配对差值先算后汇总、不同分母交叉相乘、N/A排除并保留样本计数。
- [x] 3.10 实现 `StatisticsBuilder`，只输出中位数、展示性IQR和配对差值 numerator/denominator；增加 schema/source 扫描证明无 p-value 字段、计算、文案或统计依赖。
- [x] 3.11 先写预注册决策表测试，覆盖接受率提升≥10个百分点、urgent missed不高、delay/loss≤110%的全部真值组合与阈值等号。
- [x] 3.12 实现 `ReportBuilder` 的协调假设、效率非劣和唯一 allowed claim，禁止在接受率失败时宣称协调优越，禁止在效率失败时宣称非劣。
- [x] 3.13 实现不可变 report publish 事务，发布前验证70 distinct runs、90 observations、全部 source/version/model一致和每个数字的 run/hash/reference/config 追踪；失败批次不得进入 latest。
- [x] 3.14 生成 `tests/artifacts/evaluation/` 假模型审计报告，使用相对路径并保存配置/模型/prompt/engine/metrics、调用/tokens/耗时/成本、运行和三哈希引用；测试禁止密钥、完整提示词、payload、原始响应、思维链和绝对路径。
- [x] 3.15 添加 Module 09 backend smoke：零费用 CLI→70 owner runs/90 observations→同源检查→预注册报告→重启后读取，并运行全部 Module 00–08 backend smoke 与 Module 02 golden oracle。

## 4. 最新评测 API、前端与 `/reports` 交接

- [x] 4.1 在 `tests/integration/evaluation/` 先写 `GET /api/v1/evaluations/latest` 契约测试，覆盖 completed_at desc/evaluation_id asc、稳定指标排序、闭集完整响应、仅失败/运行中时404 ApiError、GET零写/零模型调用和无其他 evaluation method/path。
- [x] 4.2 在 `server/app/modules/evaluation/` 实现只读 repository/service/router descriptor 与唯一 GET endpoint，通过现有后端自动发现注册；不得新增启动/恢复/删除 API或修改应用入口。
- [x] 4.3 在 `web/src/features/evaluation/` 建立闭集 TypeScript 类型和 API decoder，覆盖整数/有理数、N/A、模型/成本/hash审计、allowed claim及 ApiError code；拒绝前端自行重算不同结论。
- [x] 4.4 先写 EvaluationOverview 组件测试，覆盖三臂卡片、q1/median/q3展示性标签、paired delta、可行率、N/A、合成成本归因、fake/confirmed-real/not-run区分、hash状态、无报告/错误和全页面无p值文案。
- [x] 4.5 实现评测总览组件，只渲染 API 数字/claim，不硬编码业务结果，不把模型输出归因给引擎或反之。
- [x] 4.6 在 `web/src/features/reliability/routes.test.tsx` 与 Module 09 route tests 先写 descriptor 交接失败测试：`/reports` 唯一 Module 09、`/negotiation` 唯一 Module 08、现有 `ReliabilityReportPage` 直接组合且完整业务/可靠性内容保留。
- [x] 4.7 原子修改获批的 `web/src/features/reliability/routes.tsx`、`routes.test.tsx` 和 Module 09 owned route files：Module 08只移除`/reports` descriptor并保留导出视图，Module 09接管相同稳定path；不得复制视图、修改`/negotiation`或碰 Module 00入口/导航。
- [x] 4.8 只新增获批的 `web/tests/smoke/evaluation/evaluation.spec.ts`，覆盖已有可靠性报告+评测总览组合、latest成功、404空态、N/A、fake/real证据标签、无p值/无硬编码结果和唯一 descriptor；不得修改 Playwright 配置或任何既有浏览器测试。
- [x] 4.9 运行聚焦 evaluation Playwright、全部 Vitest、production build和完整串行 Playwright，确认所有 Module 00–08 reliability/report/replay journeys与新evaluation journey同时通过。

## 5. 真实评测、真实消融与最终审计

- [x] 5.1 在真实运行前重新执行完整假模型零费用流程、评分黄金、同源故障注入、费用门双spy、70/90存档和累计 smoke；任一失败则不得进入真实模型任务。
- [x] 5.2 定义并存档真实评测配置与保守费用上限，要求操作者显式 `--confirm-cost`；记录10场景、3 repeats、并发≤2、prompt/engine/metrics/config版本和短时间窗，不静默提升头条场景重复次数。
- [x] 5.3 `[依赖 LLM_API_KEY]` 当前凭据缺失，已在任何运行/调用前记录 `skipped/not-run` 并跳过5.4–5.6的执行证据；未伪造成功、费用、tokens、时延或模型版本。
- [x] 5.4 `[skipped/not-run：缺少 LLM_API_KEY，且未确认真实费用]` 未执行完整真实三臂批次，未产生70/90真实证据或任何实际模型/费用主张。
- [x] 5.5 `[skipped/not-run：缺少 LLM_API_KEY，且未确认真实费用]` 未执行真实提案业务价值消融，不以 CI 假模型敏感性替代真实业务价值。
- [x] 5.6 真实消融因前置凭据缺失保持 `skipped/not-run`，无完整性或业务价值结论；CI 假模型管道证据继续单独标记。
- [x] 5.7 运行 Module 00–09 各自 unit/integration（按模块分开避免既有 collection 冲突）、全部 backend smoke、Module 02 golden、全量 Vitest/build/Playwright，并记录通过数、跳过的真实任务及原因。
- [x] 5.8 运行静态所有权/依赖/API扫描：只允许章程六个 owned目录、D-046精确边缘和治理/OpenSpec文件；确认不含 `reliability/router.py`/`test_router.py`、生产前序其他文件、依赖/锁文件、远程启动 API、直接前序表访问或 p 值。
- [x] 5.9 运行 CodeGraph affected/impact/status，确认索引无 pending sync，并对所有获批边缘的调用者/测试影响做最终对账。
- [x] 5.10 更新 `方案/docs/progress.md`、必要的 architecture/decisions/Module 09状态和评测审计引用，保持 fake/real/not-run证据边界；不得制作 Module 10答辩材料。
- [x] 5.11 运行 `openspec validate module-09-evaluation --strict --json`、`openspec validate --all --strict --json`、无占位符扫描和 `git diff --check`，逐项核对全部 capability requirements 与 tasks/测试证据。
- [x] 5.12 完成实现后停在用户验证/归档批准门；未经明确指令不得运行 `/opsx:sync`、`openspec archive` 或把任何真实结果写入答辩材料。

## 6. 归档前默认真实 CLI 装配补齐

- [x] 6.1 先在 `tests/unit/evaluation/` 写失败测试，证明 `main/run_cli` 无注入 factory 也能延迟装配；无 `--confirm-cost` 时不读取根 `.env`、不构造 settings/client/runner、不启动存储，确认后根 `.env` 自动加载且进程环境覆盖，密钥不进入任何输出或模型 dump。
- [x] 6.2 为单智能体选择与三角色事后评价增加 Module 09 owned 的 OpenAI-compatible 结构化适配器测试与最小实现，锁定 closed schema、一次修复、prompt version、configured/actual model/token/elapsed 审计，不改变既有 `SingleAgentArm` 语义。
- [x] 6.3 在 `server/app/modules/evaluation/composition.py` 以公开 owner 服务显式构造 Module 03 run port、Module 04 proposal/candidate、Module 06 runtime、Module 08 reliability runner、Module 09 repository/runner/report/audit；增加生命周期失败测试，覆盖 start/initialize/create→run 70/90→statistics/claim→atomic publish→redacted audit→finally stop，禁止 router singleton、前序私有 persistence 和直接表访问。
- [x] 6.4 接通 `cli.py` 默认 client/runner，新增闭集无密钥 `tests/artifacts/evaluation/real-evaluation-config.json`，保留 `real-evaluation-plan.json` 为非执行审计计划；验证缺 key 仍在任何 client/run/call 前 `skipped/not-run`，有效假 transport 连通性可完成默认入口且真实网络仅在操作者提供 key、URL、model并确认费用时允许。
- [x] 6.5 更新 Module 09 章程/progress/OpenSpec 证据并运行 Module 09 unit/integration/smoke、受影响 Module 03/04/06/08、backend smoke、Vitest/build/Playwright、所有权/API/依赖/密钥扫描、CodeGraph status/impact、两级 strict validation、占位符扫描和 `git diff --check`；完成后再次停在用户验证/归档批准门，不运行 sync/archive。
