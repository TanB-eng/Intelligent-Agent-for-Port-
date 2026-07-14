# 港链灵枢 BoT_eng 文档治理 Implementation Plan

```text
Execution Status: Completed
Completed At: 2026-07-14
Result: Global validation passed; OpenSpec initialized; no production code created
```

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 `方案/docs/` 完善为具有字段级公共契约、唯一数据/文件所有权、单向依赖和完整 18 节模块章程的 BoT_eng 执行基线。

**Architecture:** 保留用户批准的 `方案/docs/` 与 `product.md` 例外，以 `decisions.md` 裁决原始方案与拆分文档的冲突。公共交互按领域拆入 `方案/docs/contracts/`，全局所有权集中记录在 `architecture.md`，11 个模块仅声明自己的边界、目录、契约和测试；OpenSpec 在文档全局门通过后初始化。

**Tech Stack:** Markdown、PowerShell、ripgrep、Git、OpenSpec CLI 1.3.1。

---

### Task 1: 固化自定义文档根和唯一权威来源

**Files:**
- Modify: `方案/docs/product.md`
- Modify: `方案/docs/architecture.md`
- Modify: `方案/docs/tech-stack.md`
- Modify: `方案/docs/progress.md`
- Modify: `方案/docs/decisions.md`
- Create: `方案/docs/workflow-prompts.md`

- [ ] **Step 1: 为全部五份全局文档补齐一致的元数据**

将 `product.md`、`architecture.md`、`tech-stack.md`、`progress.md`、`decisions.md` 的顶部统一为 fenced metadata，修订期间使用：

```text
Status: Draft — Global Validation In Progress
Version: 1.1
```

保留原有版本来源说明，但移动到正文“版本来源”中，避免把说明混入版本字段。

- [ ] **Step 2: 在 decisions.md 追加四项持久决定**

写入以下不可省略的语义：

- D-023：`方案/docs/` 和 `product.md` 是本项目对 BoT_eng 默认路径的批准例外；
- D-024：拆分文档按关注点分别权威，原始 `港航智能体方案.md` 只作为历史输入；
- D-025：公共契约以 `方案/docs/contracts/*` 为权威，跨模块写必须调用所有者服务；
- D-026：每个模块必须通过 OpenSpec、人工实施审批、边界 diff 和累计 smoke 套件。

- [ ] **Step 3: 修正 progress.md 的当前阶段和下一步**

删除“无阻塞、直接开始建立工程骨架”的旧表述，写明：

```text
当前阶段：BoT_eng 全局文档修订与验证
当前阻塞：contracts、所有权和模块章程尚未通过全局门
下一步：完成本计划，验证通过后初始化 OpenSpec，再创建 module-00-project-setup change
```

- [ ] **Step 4: 创建项目专用 workflow-prompts.md**

文件必须含“全局验证、模块启动、模块实施”三个可复制提示。所有路径固定使用：

```text
方案/docs/product.md
方案/docs/architecture.md
方案/docs/tech-stack.md
方案/docs/progress.md
方案/docs/decisions.md
方案/docs/modules/{module-file}.md
方案/docs/contracts/
```

模块启动提示必须要求：读取 Git/OpenSpec 状态、只处理一个模块、先完善章程、创建显式 change ID、生成 tasks 后停止等待用户批准。

- [ ] **Step 5: 检查错误路径和权威冲突**

Run:

```powershell
rg -n 'docs/modules|docs/PRD|权威源文档' 方案/docs
```

Expected: 只允许在 D-023/D-024 或设计历史说明中出现 BoT_eng 默认路径；不得再出现可执行的 `docs/modules/...` 路径，也不得把原始方案称为当前权威源。

- [ ] **Step 6: 提交治理基线**

```powershell
git add -- 方案/docs/product.md 方案/docs/architecture.md 方案/docs/tech-stack.md 方案/docs/progress.md 方案/docs/decisions.md 方案/docs/workflow-prompts.md
git diff --cached --check
git commit -m "docs: establish project documentation governance"
```

Expected: commit succeeds; unrelated `UI效果图/` files remain untracked.

### Task 2: 建立契约规则和平台公共契约

**Files:**
- Create: `方案/docs/contracts/README.md`
- Create: `方案/docs/contracts/platform.md`
- Modify: `方案/docs/architecture.md`

- [ ] **Step 1: 创建 contracts/README.md**

明确每个契约文件必须包含：Status、Version、Owner、Consumers、字段表、请求/响应示例、错误、兼容规则和契约测试。定义权威关系：Markdown 契约先行，代码实现后 FastAPI OpenAPI/Pydantic/TypeScript 必须与其一致，不得在模块章程复制字段定义。

- [ ] **Step 2: 定义统一标量和错误结构**

在 `platform.md` 定义以下字段：

```text
ApiError
  error.code: string
  error.message: string
  error.details: object<string, unknown> | null
  error.trace_id: string | null

HealthResponse
  status: literal["ok"]
  api_version: string
  engine_version: string | null
```

同时定义：所有 ID 为非空 ASCII 字符串；时间为场景起点后的非负整数分钟；金额为整数分；TEU 为非负整数；比例在传输层用 numerator/denominator，不传浮点百分比。

- [ ] **Step 3: 定义平台错误码**

至少包含：`VALIDATION_ERROR`、`NOT_FOUND`、`RUN_ALREADY_ACTIVE`、`STALE_CANDIDATE_SET`、`UNKNOWN_OPTION_ID`、`MODEL_UNAVAILABLE`、`RUN_NOT_RESUMABLE`、`INTEGRITY_CHECK_FAILED`、`INTERNAL_ERROR`，并为每个错误码指定 HTTP 状态和可重试性。

- [ ] **Step 4: 在 architecture.md 建立契约所有者索引**

新增表格，将 platform/scenario/engine/run-api/coordination/event-parse/reliability/evaluation 契约映射到 Module 00–09；Module 10 明确无公共运行时契约。

- [ ] **Step 5: 验证契约元数据**

```powershell
$files = Get-ChildItem 方案/docs/contracts -Filter *.md
$files | ForEach-Object {
  $text = Get-Content $_.FullName -Raw -Encoding utf8
  if ($text -notmatch 'Status:' -or $text -notmatch 'Version:' -or $text -notmatch 'Owner:') { throw "missing metadata: $($_.Name)" }
}
```

Expected: README and platform contract pass.

- [ ] **Step 6: 提交平台契约**

```powershell
git add -- 方案/docs/contracts/README.md 方案/docs/contracts/platform.md 方案/docs/architecture.md
git diff --cached --check
git commit -m "docs: define platform contract conventions"
```

### Task 3: 定义场景与确定性引擎契约

**Files:**
- Create: `方案/docs/contracts/scenario.md`
- Create: `方案/docs/contracts/engine.md`
- Modify: `方案/docs/architecture.md`

- [ ] **Step 1: 写 scenario.md 的字段级类型**

定义并给出完整字段表：`ScenarioSummary`、`ScenarioOverrides`、`ResourceCapacityInterval`、`Berth`、`Vessel`、`CargoBatch`、`OriginalAssignment`、`ScenarioSnapshot`。必须包含 `scenario_id`、`scenario_version`、`planning_horizon_minutes=4320`、`snapshot_hash`、泊位/岸桥资源日历、船舶 ETA、货物 criticality/deadline、成本整数常量和原始计划。

- [ ] **Step 2: 固化 canonical_json_sha256 归属**

在 `scenario.md` 记录 Module 01 拥有规范化 JSON 与 `snapshot_hash`：Unicode NFC、对象键按码点排序、无空白 UTF-8 JSON、无序 ID 集合排序、只允许整数数值、SHA-256 小写十六进制。Module 02 只能复用，不得另写不兼容实现。

- [ ] **Step 3: 写 engine.md 的字段级类型**

定义：`ResolvedPolicy`、`VesselAssignment`、`CargoCompletion`、`RecoveryPlan`、`EfficiencyMetrics`、`CoordinationMetrics`、`SimulationResult`、`PolicyProvenance`、`PlanProvenance`、`MetricProvenance`。明确 `feasible=false` 时 `plan=null`，硬约束违规候选不进入 `ResolutionOption`。

- [ ] **Step 4: 写调度和哈希不变量**

记录整数分钟、`[start,end)`、固定岸桥数、72 小时范围、15 分钟向上取整、同泊位不重叠、岸桥容量事件扫描，以及 snapshot→policy→plan→metrics 哈希链。

- [ ] **Step 5: 在 architecture.md 增加数据所有权总表**

逐项记录 Module 01–10 所有的数据结构和持久化表；明确场景 JSON 是场景定义唯一真相，`runs.snapshot_json` 只是 Module 03 持有的冻结副本。

- [ ] **Step 6: 验证反向依赖已消除并提交**

```powershell
rg -n 'canonical_json_sha256.*归 02|占位函数引用' 方案/docs
```

Expected: no matches outside superseded-history discussion.

```powershell
git add -- 方案/docs/contracts/scenario.md 方案/docs/contracts/engine.md 方案/docs/architecture.md
git diff --cached --check
git commit -m "docs: define scenario and engine contracts"
```

### Task 4: 定义运行、事件解析、可靠性和评测 API

**Files:**
- Create: `方案/docs/contracts/run-api.md`
- Create: `方案/docs/contracts/event-parse.md`
- Create: `方案/docs/contracts/reliability.md`
- Create: `方案/docs/contracts/evaluation.md`

- [ ] **Step 1: 完整定义场景与运行 HTTP API**

在 `run-api.md` 定义：

```text
GET  /api/v1/scenarios
GET  /api/v1/scenarios/{scenario_id}
POST /api/v1/runs
GET  /api/v1/runs
GET  /api/v1/runs/{run_id}
```

为每个端点写请求字段、响应字段、分页/排序、202/404/409/422/500 错误。`POST /runs` 请求必须包含 `scenario_id`、已确认的 `overrides`、`strategy`；响应包含 `run_id`、`status=queued`、`snapshot_hash`、`created_at`。

- [ ] **Step 2: 定义 Run 和 RunEvent**

`RunStatus` 只允许 `queued|running|paused|completed|failed`。`RunEvent` 包含 `run_id`、递增 `seq`、`stage`、`event_type`、`summary`、`payload`、`created_at`；自然语言理由不得含隐藏思维链。

- [ ] **Step 3: 定义事件解析接口**

在 `event-parse.md` 定义 `POST /api/v1/events/parse`。请求必须带 `scenario_id` 和 `event_text`；响应包含闭集 `event_type=TYPHOON_CLOSURE`、建议 overrides、warnings、source=`model_suggestion`。确认状态只存在前端，解析接口不创建运行、不保存确认状态。

- [ ] **Step 4: 定义 SSE 与恢复接口**

在 `reliability.md` 定义：

```text
GET  /api/v1/runs/{run_id}/events
POST /api/v1/runs/{run_id}/resume
```

写明 SSE `id=seq`、事件名、JSON data、`Last-Event-ID` 补发、心跳、404/409/410/500；resume 只允许 paused，响应为 202。55 秒和 85 秒预算的结果标签进入响应字段。

- [ ] **Step 5: 定义评测查询契约**

在 `evaluation.md` 定义 `GET /api/v1/evaluations/latest` 的运行元数据、三臂样本数、整数指标统计、IQR、配对差值、费用、模型版本、预注册结论和无数据 404。评测 CLI 费用确认属于 Module 09 命令契约，也在同文件记录。

- [ ] **Step 6: 检查 API 前缀与错误结构并提交**

```powershell
rg -n '(^|`)GET /|(^|`)POST /' 方案/docs/contracts
```

Expected: all HTTP routes use `/api/v1/`.

```powershell
git add -- 方案/docs/contracts/run-api.md 方案/docs/contracts/event-parse.md 方案/docs/contracts/reliability.md 方案/docs/contracts/evaluation.md
git diff --cached --check
git commit -m "docs: define frontend backend API contracts"
```

### Task 5: 定义提案、候选、协商和让步契约

**Files:**
- Create: `方案/docs/contracts/coordination.md`
- Modify: `方案/docs/architecture.md`

- [ ] **Step 1: 定义 Module 04 所有的类型**

字段级定义 `AgentProposal`、七类 `ProposalAction` 判别联合、`Conflict`、`CandidateEvaluation`、`ResolutionOption`、`ReferencePreferenceSet`、`CandidateSet`。每个类型注明 Owner=Module 04，实体 ID 必须来自冻结快照。

- [ ] **Step 2: 定义 Module 05 所有的类型**

字段级定义 `NegotiationResponse`、`Rejection`、`SelectedOption`、`DecisionTrace`。`SelectedOption` 必须能承载 `selection_mode`、`trigger_reason`、`objecting_agents`、`overridden_objections` 和与共识选择的区别，不能只保存自由文本理由。

- [ ] **Step 3: 定义 Module 06 所有的类型**

字段级定义 `Concession`、`ConcessionChoice`、`AppliedConcession`、`ConcessionBatchResult`。明确同一 `action_id` 出现多个选中让步时整批失败，返回领域错误，不保留排序第一项。

- [ ] **Step 4: 固化候选版本和共识不变量**

记录 `candidate_set_id`、`option_id` 失效规则；只有非空候选集合才能调用接受/拒绝；重生成产生全新 ID；协调者只能选择共识集合中的 option；无可行候选返回 `completed + feasible=false`。

- [ ] **Step 5: 对齐 architecture 状态图并提交**

确保架构状态图、契约字段和错误码名称一致。

```powershell
git add -- 方案/docs/contracts/coordination.md 方案/docs/architecture.md
git diff --cached --check
git commit -m "docs: define coordination contracts"
```

### Task 6: 完善全局架构与技术约束

**Files:**
- Modify: `方案/docs/architecture.md`
- Modify: `方案/docs/tech-stack.md`
- Modify: `方案/docs/product.md`

- [ ] **Step 1: 更新产品能力所有者**

在 product/architecture 对照表中为场景控制台、港区态势总览、提案卡、冲突矩阵、候选对比、协商时间线、让步节点、甘特图、决策报告、历史回放和评测报告分别指定唯一模块；“港区态势总览”归 Module 03。

- [ ] **Step 2: 用直接依赖表替换旧依赖表**

采用最终直接依赖：00无；01→00；02→00/01；03→00/01/02；04→00/01/02/03；05→00/02/03/04；06→00/03/04/05；07→00/01/03；08→00/03/05/06；09→00/01/02/03/04/05/06/08；10→00/03/04/05/06/07/08/09。

- [ ] **Step 3: 增加文件所有权和注册规则**

记录默认拥有目录 `server/app/modules/<module>/`、`web/src/features/<module>/` 和三类测试目录；Module 00 拥有根配置和稳定注册器，后续模块只新增自己的 router/route descriptor。

- [ ] **Step 4: 补齐跨切面技术选择**

在 tech-stack 中明确：本机无鉴权是显式非目标；统一 `ApiError`；结构化操作日志不记录密钥/完整提示词；数据库 schema 变化使用 Alembic 还是“首版可重建数据库”。采用最小方案：首版开发数据库可重建，不引入 Alembic；一旦存在不可丢弃运行记录，再新增迁移工具并写决定。

- [ ] **Step 5: 保留后续裁决优先级**

核对原方案中“单智能体不可见参考偏好”和“四周强制排期”等旧表述没有覆盖 D-005、D-022。

- [ ] **Step 6: 提交全局一致性修订**

```powershell
git add -- 方案/docs/product.md 方案/docs/architecture.md 方案/docs/tech-stack.md
git diff --cached --check
git commit -m "docs: align architecture ownership and dependencies"
```

### Task 7: 完善 Module 00–03 章程

**Files:**
- Modify: `方案/docs/modules/00-project-setup.md`
- Modify: `方案/docs/modules/01-scenario-data.md`
- Modify: `方案/docs/modules/02-deterministic-engine.md`
- Modify: `方案/docs/modules/03-run-api-frontend.md`

- [ ] **Step 1: 将四份文件统一为 18 个固定章节**

章节名称和顺序必须与 BoT_eng 完全一致；无前端/API/数据库的模块明确写“无，不适用”，不得合并章节。

- [ ] **Step 2: 填写唯一拥有目录与公共契约**

00 指向 platform；01 指向 scenario；02 指向 engine；03 指向 run-api。每个模块列出 `server/app/modules/...`、`web/src/features/...` 和对应 tests 目录，Module 00 另列根配置与注册器文件。

- [ ] **Step 3: 修正 Module 01/02 验收边界**

Module 01 只验证 schema、冻结、整数范围和结构性冲突前置条件；不可行/资源紧张的求解语义移到 Module 02。Module 01 拥有 canonical hash，Module 02 复用并负责后三个哈希。

- [ ] **Step 4: 补齐 Module 03 纵向切片**

明确 `GET scenarios`、`POST runs`、轮询查询、FCFS 甘特图、指标卡和港区态势总览；持久化只拥有 runs/run_events；场景通过 Module 01 读取。

- [ ] **Step 5: 增加 smoke 测试与累计门**

00：health + 前端壳；01：场景加载；02：黄金调度；03：页面启动 FCFS。每个模块完成条件都包含运行全部 `tests/smoke/`。

- [ ] **Step 6: 验证章节数并提交**

```powershell
Get-ChildItem 方案/docs/modules/0[0-3]-*.md | ForEach-Object {
  $count = (Select-String -Path $_.FullName -Pattern '^## [0-9]+\.' -Encoding utf8).Count
  if ($count -ne 18) { throw "$($_.Name): $count sections" }
}
```

Expected: all four modules report 18 sections.

```powershell
git add -- 方案/docs/modules/00-project-setup.md 方案/docs/modules/01-scenario-data.md 方案/docs/modules/02-deterministic-engine.md 方案/docs/modules/03-run-api-frontend.md
git diff --cached --check
git commit -m "docs: complete module charters 00 through 03"
```

### Task 8: 完善 Module 04–07 章程

**Files:**
- Modify: `方案/docs/modules/04-proposals-candidates.md`
- Modify: `方案/docs/modules/05-consensus-selection.md`
- Modify: `方案/docs/modules/06-concessions-fallback.md`
- Modify: `方案/docs/modules/07-event-parse.md`

- [ ] **Step 1: 补齐 18 节和唯一目录**

04 只拥有提案/冲突/候选；05 只拥有单轮协商/选择/重放；06 拥有两轮组合图/让步/不可行；07 拥有事件解析。所有公共字段引用 coordination 或 event-parse，不在模块文件重复定义。

- [ ] **Step 2: 修正 Module 04 测试矛盾**

补齐第三条船公司消融；“候选取舍不同”定义为至少两个候选的五项效率向量或三角色偏好满足向量不同；为 30 场景 Pareto 规模指定测试报告路径。

- [ ] **Step 3: 修正 Module 05 选择语义**

删除“无冲突自动跳过协商”的宽泛规则；仅在候选集合中唯一可选项且三方评价规则可确定时直达选择。兜底结构必须包含触发原因、反对方和覆盖异议。

- [ ] **Step 4: 修正 Module 06 原子让步**

同一动作的多让步使整批失败；成功批次一次事务提交。Module 06 通过 Module 04 CandidateService 重生成，不直接改候选表。

- [ ] **Step 5: 修正 Module 07 场景上下文**

事件解析请求带 scenario_id；确认只在客户端；解析失败不阻止用户改用结构化表单启动。

- [ ] **Step 6: 增加累计 smoke 并提交**

```powershell
Get-ChildItem 方案/docs/modules/0[4-7]-*.md | ForEach-Object {
  $count = (Select-String -Path $_.FullName -Pattern '^## [0-9]+\.' -Encoding utf8).Count
  if ($count -ne 18) { throw "$($_.Name): $count sections" }
}
```

```powershell
git add -- 方案/docs/modules/04-proposals-candidates.md 方案/docs/modules/05-consensus-selection.md 方案/docs/modules/06-concessions-fallback.md 方案/docs/modules/07-event-parse.md
git diff --cached --check
git commit -m "docs: complete module charters 04 through 07"
```

### Task 9: 完善 Module 08–10 章程

**Files:**
- Modify: `方案/docs/modules/08-reliability.md`
- Modify: `方案/docs/modules/09-evaluation.md`
- Modify: `方案/docs/modules/10-demo-materials.md`

- [ ] **Step 1: 补齐 18 节和唯一目录**

08 拥有可靠性包装器、SSE 和 checkpoint；09 拥有评测 CLI/结果；10 只拥有 README、部署说明、演示脚本、答辩材料和回放清单等交付文件。

- [ ] **Step 2: 修正 Module 08 验收样本数**

真实模型中位时延至少使用 3 次完整冒烟；单次冒烟只验证连通性，不得称为中位数。08 明确依赖 03、05、06。

- [ ] **Step 3: 补齐 Module 09 评测边界**

记录 10 场景 × (FCFS 1 + 单智能体 3 + 多智能体 3)；三臂同一 preference_set_hash；n=3 不做显著性检验；费用闸门无确认不执行。

- [ ] **Step 4: 补齐 Module 10 测试和依赖**

直接依赖写为 03、04、05、06、07、08、09；增加部署清洁环境测试、六分钟三次彩排、断网/超时/刷新/重启演练和数字追溯检查。

- [ ] **Step 5: 验证章节数并提交**

```powershell
Get-ChildItem 方案/docs/modules/*.md | ForEach-Object {
  $count = (Select-String -Path $_.FullName -Pattern '^## [0-9]+\.' -Encoding utf8).Count
  if ($count -ne 18) { throw "$($_.Name): $count sections" }
}
```

Expected: all 11 module files have exactly 18 sections.

```powershell
git add -- 方案/docs/modules/08-reliability.md 方案/docs/modules/09-evaluation.md 方案/docs/modules/10-demo-materials.md
git diff --cached --check
git commit -m "docs: complete module charters 08 through 10"
```

### Task 10: 执行全局验证并初始化 OpenSpec

**Files:**
- Modify: `方案/docs/progress.md`
- Modify: `方案/docs/product.md`
- Modify: `方案/docs/architecture.md`
- Modify: `方案/docs/tech-stack.md`
- Modify: `方案/docs/decisions.md`
- Create/Modify: OpenSpec initialization files generated by `openspec init . --tools codex`

- [ ] **Step 1: 验证全局文档元数据**

```powershell
$globals = 'product.md','architecture.md','tech-stack.md','progress.md','decisions.md'
foreach ($name in $globals) {
  $text = Get-Content "方案/docs/$name" -Raw -Encoding utf8
  if ($text -notmatch 'Status:' -or $text -notmatch 'Version:') { throw "missing metadata: $name" }
}
```

- [ ] **Step 2: 验证契约和所有者**

```powershell
$contracts = Get-ChildItem 方案/docs/contracts -Filter *.md
if ($contracts.Count -ne 9) { throw "expected 9 contract documents including README" }
$contracts | ForEach-Object {
  $text = Get-Content $_.FullName -Raw -Encoding utf8
  if ($text -notmatch 'Status:' -or $text -notmatch 'Version:' -or $text -notmatch 'Owner:') { throw "invalid contract metadata: $($_.Name)" }
}
```

- [ ] **Step 3: 验证模块章节、依赖和能力所有者**

运行全部章节计数；人工对照 architecture 的依赖表确保每个直接依赖编号更小；对照 product 能力表确保每项能力恰有一个所有者。检查 `ResolvedPolicy`、`RunEvent`、`ReferencePreferenceSet`、`Concession` 和评测结果都只有一个声明所有者。

- [ ] **Step 4: 回测 Module 00**

只读取五份全局文档、contracts、`00-project-setup.md` 和 Git 状态，确认能够确定：目标、目录、依赖管理选择、health 契约、测试命令、拥有文件、非目标、OpenSpec change ID 和验收门。发现缺口先修文档，不初始化模块实现。

- [ ] **Step 5: 将全局状态更新为 Approved for Module 00**

只有前四步通过后，把五份全局文档更新为：

```text
Status: Approved for Module 00
Version: 1.1
```

progress 写入验证证据和下一步：初始化 OpenSpec 后创建 `module-00-project-setup`，生成 tasks 并等待用户实施批准。

- [ ] **Step 6: 初始化 OpenSpec**

```powershell
openspec init . --tools codex
openspec list
```

Expected: `openspec/` and Codex integration instructions are created; list succeeds with no active change. Do not create or apply Module 00 change in this documentation task.

- [ ] **Step 7: 最终检查并提交**

```powershell
git diff --check
git status --short
git add -- 方案/docs
if (Test-Path openspec) { git add -- openspec }
if (Test-Path AGENTS.md) { git add -- AGENTS.md }
if (Test-Path .codex) { git add -- .codex }
git diff --cached --check
git commit -m "docs: approve bot-eng baseline for module 00"
git log --oneline --decorate -10
```

Expected: documentation and OpenSpec baseline are committed; no production `web/` or `server/` implementation exists; no commit is pushed to GitHub.
