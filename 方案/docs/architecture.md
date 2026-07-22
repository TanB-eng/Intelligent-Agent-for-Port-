# architecture.md — 系统架构与公共契约

```text
Status: Approved for Module 00
Version: 1.8
```

版本来源：以 v2.2.1 架构为主干，合并 55/85 秒预算、哈希规范、状态机和让步裁决；冲突时以 `decisions.md` 为准。

## 一、系统总览

单机、单进程、单活动推演。FastAPI 托管前端构建产物;LangGraph 编排五个智能体;确定性 Python 引擎负责候选生成所需的调度、校验、效率指标与哈希;SQLite 持久化。协调接受、异议、让步与偏好满足结果由 Module 05 计算。大模型只负责理解、提案、评价和选择,**模型输出不得绕过结构化校验和硬约束**。

## 二、五个智能体与权限边界

| 智能体 | 职责 | 允许输出 |
|---|---|---|
| 事件研判 | 运行前解析自然语言事件 | 封港时长、关闭泊位、可用岸桥数 |
| 港口运营 | 码头作业目标 | SetVesselPriority、SetBerthPreference、RequestCraneCount |
| 船公司 | 航线与船期目标 | RequestStartWindow、AcceptDelay |
| 货主保障 | 货物交付目标 | ProtectCargoBatch、SetCargoOrder |
| 协调决策 | 从共识集合中选择 | 唯一 `option_id` + 简短理由 + 异议引用 |

`ProposalAction` 为封闭判别联合,仅上述 7 类,禁止自由扩展。每项动作含 `action_id`、实体 ID、结构化参数、`source_refs` 和 ≤200 字业务理由。

智能体不得:创建不存在的船舶/泊位/货物/岸桥;修改真实截止时间;自行计算延误、成本和优化比例;绕过候选直接生成最终计划;创建权重或成本。所有实体 ID 必须来自冻结的 ScenarioSnapshot。

## 三、固定工作流

### 运行前

```text
用户输入自然语言事件
→ 事件研判智能体解析（仅 TYPHOON_CLOSURE;仅封港时长/关闭泊位/可用岸桥数）
→ Pydantic 闭集校验（修复一次,仍非法返回 422）
→ 前端显示解析结果与警告
→ 用户确认结构化参数（表单显式值优先;未确认不创建运行）
→ 冻结 ScenarioSnapshot
```

### 主状态图

```text
freeze_snapshot
→ calculate_baseline（FCFS）
→ collect_proposals（三业务智能体并行;同时形成 ReferencePreferenceSet 存档）
→ validate_proposals
→ detect_conflicts
→ generate_candidate_policies
→ build_and_simulate_candidates
    ├─ 可行候选为空:
    │   ├─ round=1 且存在可放宽软偏好
    │   │   → request_concession_choices_without_options（只向冲突动作所有者展示让步,不做空选项集接受/拒绝调用）
    │   │   → apply_concessions → regenerate_candidates(round=2)
    │   │   → 重新进入本节点（重生成路径同样必须过空候选检查,D-019）
    │   └─ 无让步或 round=2 仍为空 → completed + feasible=false
    └─ 非空: collect_option_responses(round=1)
        ├─ 有共识 → select_option
        ├─ 无共识且有让步 → apply_all_concessions → regenerate_candidates
        │   → collect_option_responses(round=2)
        │       ├─ 有共识 → select_option
        │       └─ 无共识 → deterministic_fallback
        └─ 无共识且无人让步 → deterministic_fallback（不重复相同调用）
→ replay_selected_option（冻结快照重放,核对三哈希）
→ finalize_report
```

不变量:`collect_option_responses` 只能在候选非空时执行。无任何可行候选时输出不可行诊断,不生成"可执行的最小损失方案"。

## 四、共识规则

每轮三个业务智能体并行评价当前全部候选,返回:

```text
NegotiationResponse
- agent_role / round_index / candidate_set_id
- acceptable_option_ids[]
- rejections[{option_id, reason_code, blocking_action_ids[]}]
- selected_concession_id | null
```

```text
consensus_set = 港口 ∩ 船公司 ∩ 货主 的 acceptable_option_ids
```

- 恰一个共同接受选项:直接选中,省略协调模型调用;
- 多个:协调智能体从集合中选一个,**不得选集合之外的选项**;
- 为空:尝试让步;
- 两轮后仍无共识:最小遗憾兜底并记录异议。

## 五、让步规则

`Concession` 由确定性冲突引擎生成,模型只能选 `concession_id`,不得自由编写:

```text
Concession: concession_id / conflict_id / owner_agent / target_action_id / patch / predicted_effect
```

允许模板:岸桥请求减 1 台(最低 1 台);作业窗口后放宽 30 分钟(不超场景最大延误);删除泊位偏好;船舶优先级降一位;非紧急货物优先级降一位。

约束:

- `criticality=emergency`(医疗)批次不得取消保护;
- 让步单向放宽,后续轮次不得恢复原偏好;
- 同一动作每次运行最多让步一次;每个智能体每轮最多选一个让步;
- 同一轮被选中的全部让步基于让步前快照校验后**一个事务原子应用**;不允许两个让步修改同一 `action_id`;
- 提交后只重新生成一次候选;第二轮不再生成新让步;
- 让步必须减少当前冲突,不能引入未知实体;只有动作参与当前冲突的智能体才收到对应让步选项。

`predicted_effect` 仅为引擎局部预估;重新仿真后产生 `realized_effect`,前端分别标注"引擎预估"和"重算结果"。

## 六、轮次与选项失效

- `round_index=1` 为第一次候选响应;只有成功应用至少一个让步才进入 `round_index=2`;第二轮结束必须终止;
- 每次重新生成候选创建新 `candidate_set_id` 与全新 `option_id`;旧选项标记 `superseded`,前端灰显留审计;
- 响应携带的 `candidate_set_id` 非当前集合时按过期响应拒绝;过期/未知 `option_id` 返回领域错误。

## 七、候选生成与共识保护截断

### 候选维度（组合上限 4×3×4×3 = 144）

- 船舶顺序 ≤4:ETA 顺序、港口提案、船期紧迫度、货物截止时间;
- 泊位偏好 ≤3:原计划、港口提案、最早可用兼容泊位;
- 岸桥方案 ≤4:港口请求、平均分配、紧急任务优先、最低资源;
- 货物顺序 ≤3:原计划、货主提案、截止时间顺序。

处理顺序:规范化 JSON 去重 → 构造调度 → 仿真 → 删除硬约束不可行 → 五指标 Pareto 非支配筛选 → 共识保护截断至最多 `max_candidates`(默认 6)。

Pareto 指标(均越小越好):`urgent_missed_teu`、`total_vessel_delay_minutes`、`max_vessel_delay_minutes`、`recovery_minutes`、`simulated_loss_cents`。

### 共识保护截断（六槽位,D-007）

依次保留:① 港口偏好满足比例最高;② 船公司偏好满足比例最高;③ 货主偏好满足比例最高;④ `min_role_preference_satisfaction` 最高的平衡候选;⑤ `simulated_loss_cents` 最低的效率候选;⑥ 五项效率指标序位和最低。同一候选占多槽时去重,空余按效率序位和、`policy_hash` 补齐;最终按 `option_id` 稳定排序。

偏好满足比较使用整数分子/分母交叉相乘,不用浮点。`max_candidates` 进入 `engine_version` 与运行审计,调整即变更评测口径,不得静默修改。黄金测试:主场景的三方可接受平衡候选在截断后必须存活;30 个回归场景记录截断前 Pareto 集合大小。

**单智能体臂使用完全相同的截断规则**:统一提案按动作类型归属映射到三个角色后套用同一六槽位(D-009)。

## 八、最小遗憾兜底

仅用于:无共识、协调输出非法且修复失败、时间预算耗尽。排序:

```text
objecting_agent_count → urgent_missed_teu → simulated_loss_cents
→ total_vessel_delay_minutes → recovery_minutes → option_id
```

结果必须展示 `selection_mode=deterministic_fallback`、触发原因、反对角色、被覆盖异议、与共识选择的区别,不冒充智能体共识。

## 九、确定性调度器

构造式贪心,不宣称全局最优:

- 时间为相对场景起点的整数分钟;TEU、成本分、岸桥数均为整数;`crane_rate_teu_per_hour` 为正整数;
- 作业区间 `[start, end)` 半开;每艘船一次靠泊、整个作业期固定岸桥数,不支持中途增减/转移;
- 按策略船舶顺序依次搜索最早可行时隙;先偏好泊位,再按泊位 ID;
- 同一泊位区间不重叠;事件扫描校验任意时刻岸桥总数 ≤ 资源日历容量;
- 作业不早于船舶 ETA 和港口重开时间;封港、泊位关闭、岸桥降容统一表示为资源时间日历;
- 规划范围为港口重开后 72 小时，`horizon_end=closure_minutes+4320`；冻结后的全部资源日历必须覆盖 `[0,horizon_end)`，超出判该候选不可行。该日历前置条件由独立 `module-01-horizon-fix` 交付后才允许实施 Module 02。

```text
raw_minutes = ceil(60 × workload_teu ÷ (crane_count × crane_rate_teu_per_hour))
duration_minutes = ((raw_minutes + 14) // 15) × 15
```

同船货物按策略顺序连续卸载,批次完成时间用相同整数公式按累计 TEU 计算。

给定相同的 `ScenarioSnapshot + ResolvedPolicy + engine_version + metrics_version`,必须得到逐字段一致的 `RecoveryPlan` 和 `SimulationResult`。

FCFS 的唯一默认策略为：船舶按 `(eta_minute,vessel_id)` 升序；每船请求 `min(2,max_crane_count)` 台岸桥；泊位偏好为空并搜索全部兼容泊位的最早可行时隙，同一时刻并列取最小 `berth_id`；开始窗口为 `[eta_minute,horizon_end]`；延误上限为 null；保护批次和来源动作均为空；货物按原始顺序。降容使固定请求处处不可行时 FCFS 如实返回不可行，不自动减桥。字段级语义与哈希载荷以公共契约第4节为准。

## 十、指标与成本

- 保存原始整数计数:`urgent_ontime_teu`、`urgent_total_teu`、`urgent_missed_teu`;比例只在展示层计算;`urgent_total_teu=0` 时显示 N/A,不写伪造的 0%/100%,不参与跨场景平均(D-012);
- 模拟总损失 = `delay_minutes × delay_cost_cents_per_minute + missed_teu × miss_penalty_cents_per_teu + changed_berth_count × berth_change_cost_cents`;
- `changed_berth_count` 相对**台风发生前的原始计划**,不相对 FCFS(D-013);
- 硬约束违规数为引擎不变量,不作为策略间比较指标(D-002)。

## 十一、核心数据契约

字段级公共契约以 `方案/docs/contracts/前后端对接文档.md` 为唯一权威。文件集中查阅入口，类型所有权仍按章节拆分：

| 契约 | 所有者 | 主要消费者 |
|---|---|---|
| [第2节：平台公共契约](contracts/前后端对接文档.md#module-00-platform) | Module 00 | 全模块、前后端 |
| [第3节：场景与快照](contracts/前后端对接文档.md#module-01-scenario) | Module 01 | 02/03/04/07/09、前端 |
| [第4节：确定性引擎](contracts/前后端对接文档.md#module-02-engine) | Module 02 | 03/04/05/06/09、前端；仅含效率指标 |
| [第5节：运行 API](contracts/前后端对接文档.md#module-03-run-api) | Module 03 | 04–10、前端 |
| [第6节：提案/候选类型](contracts/前后端对接文档.md#module-04-06-coordination) | Module 04 | 05/06/08/09、前端 |
| [第6节：评价/选择及协调结果类型](contracts/前后端对接文档.md#module-04-06-coordination) | Module 05 | 06/08/09、前端 |
| [第6节：让步类型](contracts/前后端对接文档.md#module-04-06-coordination) | Module 06 | 08/09、前端 |
| [第7节：事件解析](contracts/前后端对接文档.md#module-07-event-parse) | Module 07 | 01/03、前端 |
| [第8节：可靠性](contracts/前后端对接文档.md#module-08-reliability) | Module 08 | 03/05/06/09、前端 |
| [第9节：评测](contracts/前后端对接文档.md#module-09-evaluation) | Module 09 | Module 10、前端 |

模块文件只引用本文档相应章节，不复制字段形状。后续模块只能依赖已发布契约，不能引用其他模块内部 Pydantic/SQLAlchemy/TypeScript 实现。

来源追踪定位为**来源追溯**而非因果证明:策略字段 → `action_id`/`concession_id`/默认规则 ID;计划字段 → `policy_hash` + 调度规则 ID + `engine_version`;指标 → `plan_hash` + 公式版本 + 输入字段。

## 十二、规范化哈希

`canonical_json_sha256(value)` 由 Module 01 唯一拥有：全部数值为整数；对象键按 Unicode 码点排序；无空白 JSON；UTF-8 + NFC；无序 ID 集合先排序；SHA-256。Module 02 复用它构建后三个哈希，不得另写规范化实现；展示理由、时间戳和自然语言不进哈希。

哈希链:`snapshot_hash` → `policy_hash`(契约列明的策略语义字段+snapshot_hash+engine_version) → `plan_hash`(调度结果+policy_hash+snapshot_hash+engine_version) → `metrics_hash`(效率整数指标+plan_hash+metrics_version)。协调结果不进入 `SimulationResult` 或 `metrics_hash`。

最终选项用冻结快照重放并逐项核对三个结果哈希;不一致属系统完整性故障,运行进入 `failed`。测试固定至少一个黄金 JSON 及其预期 SHA-256。

## 十三、API

```text
GET  /api/v1/health
GET  /api/v1/scenarios          GET /api/v1/scenarios/{id}
POST /api/v1/events/parse
POST /api/v1/runs               GET /api/v1/runs    GET /api/v1/runs/{id}
GET  /api/v1/runs/{id}/events   （SSE,带递增 seq,支持 Last-Event-ID 续传）
POST /api/v1/runs/{id}/resume
GET  /api/v1/evaluations/latest
```

`POST /api/v1/runs` 只接收用户确认后的结构化参数：成功 202、非法 422、已有活动运行 409。SSE 事件先写库再推送；断开只影响展示，不改变运行状态。请求、响应、字段类型和错误码以《前后端对接文档》第5、7、8、9节为准。

### 前端公共挂载点

应用壳固定提供四个跨模块挂载点：`/scenarios`（场景控制台）、`/overview`（港区态势）、`/negotiation`（智能体协商）、`/reports`（决策报告）。Module 00 提供空壳和 fallback；后续模块通过《前后端对接文档》第2节定义的 `RouteDescriptor` 挂载内容，不直接修改应用入口或固定路由表。路径、挂载 ID、自动发现和重复判定以该契约为准。

## 十四、运行状态与失败语义

```text
queued | running | paused | completed | failed
```

- `paused`:模型超时、429、服务不可用、进程重启后待继续;
- `failed`:哈希重放不一致、数据库损坏、调度器不变量破坏;
- `completed + feasible=false`:业务上无可行方案(不是系统故障);
- 模型传输错误最多重试两次;结构化输出错误允许一次定向修复;业务智能体修复后仍非法则暂停;
- 协调智能体返回未知 `option_id`:修复一次,仍非法则在当前共识集合内确定性兜底并标注;
- 云 API 完全不可用:不伪造实时协商,只允许明确标记的历史回放。

## 十五、模型时延预算

| 阶段 | 并行调用 | 输入上限/次 | 输出上限/次 | 阶段时限 |
|---|---:|---:|---:|---:|
| 事件解析(运行前) | 1 | 1500 | 400 | 8秒 |
| 三方提案 | 3 | 2500 | 600 | 15秒 |
| 第一轮响应 | 3 | 3500 | 400 | 12秒 |
| 第二轮响应 | 0或3 | 3500 | 400 | 12秒 |
| 协调选择 | 0或1 | 3500 | 250 | 8秒 |

每阶段最多一次重试或修复;全运行最多增加 2 次重试调用。**55 秒软预算**:不再进入第二轮,用当前可行候选执行时间预算兜底;**85 秒硬预算**:进入 `paused` 并展示历史回放入口。中位耗时目标 ≤60 秒,在线运行 ≤90 秒。真实模型接入后记录每阶段延迟、tokens 和失败原因。

## 十六、评测架构

三臂共享同一 `ScenarioSnapshot`、候选引擎、调度器、截断规则与指标公式:

- **FCFS**:无模型调用;按 ETA 排序、每船默认 2 桥(不超单船上限)、最早可用兼容泊位、原始货物顺序;
- **单智能体**:**可见同一份 ReferencePreferenceSet**(D-005);在同源候选池上一次调用自由选择 `option_id`,无共识约束、无让步;选择后三个业务角色各做一次只读事后评价(评价角色同样可见参考偏好集),不允许改方案;
- **多智能体**:三角色分别提案(即参考偏好集来源)、交叉评价、让步、共识/兜底。

`ReferencePreferenceSet` 每个"场景+重复序号"生成一份:由三个业务智能体的提案调用引出,存档并哈希(`preference_set_hash`);多智能体以其为第一轮提案,单智能体读同一份,三种策略最终结果统一与其比较。

**严格保留口径(D-003/D-004)**:偏好型动作(泊位偏好、岸桥数、货物顺序、船舶优先级)= 最终策略包含原值;约束型动作(时间窗、延误容忍、批次保护)= 最终计划满足**原始未放宽**的约束。主动让步、被减桥、被放宽、被取消偏好、被降优先级、被兜底覆盖均不算保留;主动让步单独统计。

评测 CLI 直接调用引擎(不走 HTTP、绕过单任务锁),顺序或最大并发 2;执行前输出费用上限,显式传 `--confirm-cost` 才开始。审计保存:场景哈希、模型名与响应中的实际模型版本、提示词版本、引擎版本、运行事件、三个结果哈希。

“绕过单任务锁”只通过 Module 03 所有者发布的本地 `EvaluationRunPort` 实现：评测运行复用 `runs`、`run_events`、冻结快照和所有者状态转换，但 `active_slot` 全程为 null，不进入 HTTP worker。普通 HTTP 创建的活动运行仍唯一占用 `active_slot=1`，五个既有 API 和 `409 RUN_ALREADY_ACTIVE` 不变。CLI 并发上限2由 Module 09 强制；Module 09 只拥有批次/结果/报告表，不直接写前序表。

每个场景的 FCFS 只执行一次；其确定性计划分别对 repeat 0/1/2 的参考偏好集做严格事后评分。单智能体和多智能体每个 repeat 各运行一次，因此总执行数为 `10×(1+3+3)=70`，而每个 `(scenario, repeat)` 仍形成三臂同源评分。Module 06 runtime 以可选参数接收已持久化参考集与 repeat index，默认参数保持普通运行逐字节兼容；Module 08 以纯加法 `run_evaluation` 复用 checkpoint、预算和脱敏模型审计，现有 runner 入口和 router 不变。

注入参考集的真实性只通过 Module 04 公开的 `CandidateService.get_reference_set(id)` 纯读端口核对：缺失返回 `None`，存在则必须与注入值完全相等。该读取零写库、零缓存变更、零事件；Module 06 在场景、快照、repeat、提案运行归属或持久化值不匹配时，必须先于任何候选/协商/让步/选择/事件写入失败。

## 十七、模块清单、串行顺序与依赖

模块严格串行，顺序即优先级；团队人数不改变模块边界和交接门。每模块以验收与累计 smoke 测试锁定后关闭，后续模块不得破坏已锁定测试。

| # | 模块 | 依赖 | 完成后系统状态 |
|---|---|---|---|
| 00 | project-setup | — | 前后端骨架可启动 |
| 01 | scenario-data | 00 | 场景可加载、快照可哈希 |
| 02 | deterministic-engine | 00,01 | 引擎黄金测试通过 |
| 03 | run-api-frontend | 00,01,02 | 页面可跑 FCFS、看态势/甘特图(**纵向切片**) |
| 04 | proposals-candidates | 00,01,02,03 | 假模型下提案→冲突→候选 |
| 05 | consensus-selection | 00,02,03,04 | 单轮共识全流程+哈希重放 |
| 06 | concessions-fallback | 00,03,04,05 | 让步/第二轮/兜底调用编排/不可行分支 |
| 07 | event-parse | 00,01,03 | 自然语言事件→确认→推演 |
| 08 | reliability | 00,03,05,06 | SSE/checkpoint/暂停恢复/时延预算 |
| 09 | evaluation | 00,01,02,03,04,05,06,08 | 三臂评测报告 |
| 10 | demo-materials | 00,03,04,05,06,07,08,09 | 演示与答辩就绪 |

表中列直接调用或直接消费契约的依赖，Module 00 作为平台依赖显式列出；所有编号均小于当前模块编号，无循环。后续模块不得把传递依赖当作可直接使用的内部接口。

## 十八、数据与持久化唯一所有权

| 模块 | 唯一拥有的数据/持久化结构 | 公开访问方式 |
|---|---|---|
| 00 | `ApiError`、`HealthResponse`；无业务表 | platform contract |
| 01 | 场景 JSON、回归意图 sidecar manifest、资源日历、原始计划、`ScenarioSnapshot`、`snapshot_hash` | `ScenarioService`；manifest 仅供测试 harness 读取，不进快照 |
| 02 | `ResolvedPolicy`、`RecoveryPlan`、`SimulationResult`、效率指标、引擎 provenance | 纯函数 Engine API |
| 03 | `runs`、`run_events`、运行最终结果 | `RunService`、`RunEventWriter`、只读 Run API；`AppPersistenceGateway` 仅共享 engine/session/单写者能力，不开放 Module 03 表权限 |
| 04 | `agent_proposals`、`conflicts`、`candidate_sets`、`candidate_evaluations`、`reference_preference_sets` | `ProposalService`、`CandidateService` |
| 05 | `negotiation_responses`、`selected_options`、`decision_traces`、`CoordinationOutcome` | `ConsensusService` |
| 06 | `concessions` | `ConcessionService` |
| 07 | `ParsedEvent`；无持久化表 | Event Parse API |
| 08 | `checkpoints.db` 中 LangGraph checkpoint；无 app.db 业务表 | `ReliabilityRunner` |
| 09 | `evaluation_runs`、`evaluation_results`、评测报告；70个策略 run ID 与前序所有者记录的关联 | Evaluation API/CLI；不直接写前序表 |
| 10 | 无运行时数据 | 文档交付物 |

场景定义只存在版本化 JSON，不建立第二份 `scenarios` 数据库真相。`runs.snapshot_json` 是冻结副本，字段语义仍归 Module 01。跨模块写必须调用所有者服务；跨模块读使用发布的只读接口，不直接访问其他模块表。

## 十九、产品能力唯一所有者

| 产品能力 | 所有模块 |
|---|---|
| 工程入口、健康检查、模块注册器 | 00 |
| 场景文件、资源日历、冻结快照 | 01 |
| FCFS、调度、仿真、效率指标、哈希 | 02 |
| 场景控制台、港区态势总览、FCFS 甘特图、运行 API | 03 |
| 提案卡、冲突矩阵、候选对比、候选生成子流程 | 04 |
| 单轮协商子图、接受/拒绝、协调选择、协调结果、重放、决策报告 | 05 |
| 两轮组合图、让步节点、过期候选、不可行诊断 | 06 |
| 自然语言事件解析与确认前预览 | 07 |
| SSE、checkpoint、暂停恢复、时延预算、历史回放 | 08 |
| 三臂评测、消融、评测报告 API | 09 |
| 部署说明、演示脚本、答辩材料、彩排清单 | 10 |

## 二十、目录与文件所有权原则

```text
web/                  前端
server/               后端(引擎、智能体、API 分层清晰)
server/data/scenarios/ 版本化场景与数据来源说明
方案/docs/            本文档体系(全局文档 + contracts/ + modules/)
```

模块默认拥有 `server/app/modules/<module>/`、`web/src/features/<module>/`、`tests/unit/<module>/`、`tests/integration/<module>/`、`tests/smoke/<module>/`。Module 00 另拥有根配置、应用入口、锁文件、四个固定前端挂载点和稳定模块注册器；后续模块通过自己目录内的 router/route descriptor 注册，不直接修改其他模块文件。后端按模块导入路径字典序加载，前端按 `moduleId`、`routeId`、文件路径字典序加载；重复 ID、重复 method/path 或重复前端挂载点必须启动/构建失败，详细字段规则以平台公共契约为准。

根依赖清单与锁文件仍由 Module 00 唯一拥有。后续模块只有在其章程和已获人工批准的 OpenSpec tasks 同时列明“技术栈已批准的依赖、精确清单/锁文件和最小变更范围”时，才可把这些文件作为受控共享文件更新；允许的改动仅限增加/移除该模块直接需要的已批准依赖并机械重生成锁文件，不转移文件所有权，也不得借机修改应用入口、构建策略或无关依赖。Module 03 的受控范围仅为 `server/pyproject.toml`、`server/uv.lock` 中的 SQLAlchemy/aiosqlite，以及 `web/package.json`、`web/package-lock.json` 中的 ECharts。

Module 08 的受控依赖范围仅为在 `server/pyproject.toml` 增加 `langgraph-checkpoint-sqlite>=3.1,<4` 并机械更新 `server/uv.lock`；该包提供技术栈已批准但当前未落锁的异步 SQLite checkpointer。不得同时引入 Redis/PostgreSQL checkpointer、LangChain 应用层、前端依赖或修改构建配置。

Module 06 的组合接管不允许前序模块反向导入后序模块。Module 03 的策略 executor 注册以显式优先级选择 provider：Module 05 提供优先级5的基础单轮 `multi_agent`，Module 06 提供优先级6的两轮组合，最高优先级并列必须启动失败。前端由 Module 06 接管 `/negotiation` 与 `/reports` 的最终 route provider 并组合 Module 04/05 已发布组件；Module 05 保留页面组件所有权但不再重复登记同一挂载。该受控交接只允许修改 Module 06 章程第9节列出的公共边缘文件，不能改变 HTTP 路径、Module 03 表/状态机、Module 04 候选算法或 Module 05 兜底排序。

Module 07 以相同的单向静态组合原则接管 `/scenarios` 的最终 route provider：Module 03 保留 `ScenarioConsole`、override 表单、确认/运行提交和 `/overview` descriptor 的所有权，并发布只含当前场景和原子 `applyDraftOverrides` 回调的 `ScenarioConsoleEventExtension` render port；该回调同时替换 draft 并使确认失效。Module 07 传入事件解析 renderer，Module 03 不导入 Module 07。实施只允许修改 Module 07 章程第9节列出的两个 Module 03 前端边缘及其直接单测，不新增通用插件框架、不复制场景控制台、不改变 `POST /runs` 语义。

Module 08 继续沿单向静态组合原则接管 `/negotiation` 与 `/reports` 的最终 route provider：Module 06 保留 `ConcessionNegotiationView`、`ConcessionReportView` 和业务让步/报告类型所有权；Module 08 组合可靠性状态、SSE、恢复、预算与回放外壳，不复制业务时间线。Module 06 不导入 Module 08。后端 Module 08 以 priority 8 注册 `multi_agent` executor/read model，包裹 Module 06 priority 6 的完整两轮实现；Module 03 仍只按最高 priority 选择 provider，同优先级冲突必须启动失败。可靠性 checkpoint 只进入 Module 08 所有的 `checkpoints.db`，运行状态和事件仍由 Module 03 service/writer 单写者拥有。

Module 08 为了不重算已完成阶段，只能通过 Module 06 发布的窄 continuation port 注入模型客户端、阶段完成 hook 和恢复游标；它不得导入 Module 04–06 repository/行模型或复制业务节点。Module 03 向 Module 08 发布按 seq 读取/订阅事件、原子暂停遗留运行和排队恢复的窄端口；这些端口不暴露 `runs`/`run_events` 表或 session 权限。若实施需要超出 Module 08 章程第9节的共享边缘，必须先做影响分析并重新取得用户批准。

Module 09 经 D-046 获得四组受控边缘，并经同一 decision 附录获得一条 Module 04 纯读边缘和一条 Playwright add-only 边缘：Module 03 本地 `EvaluationRunPort`；Module 04 `CandidateService.get_reference_set(id)`；Module 06 可选参考集/repeat 注入；Module 08 加法式可靠评测入口；`/reports` descriptor 从 Module 08 到 Module 09 的静态交接；以及只新增 `web/tests/smoke/evaluation/evaluation.spec.ts`。Module 03 HTTP active slot 与五个 API 不变；Module 04 读取零变更且缺失不构造默认值；Module 06 未注入路径逐字节兼容，注入校验失败先于任何后续写；Module 08 `__call__` 和 backend router 不变。Module 09 成为 `/reports` 唯一 descriptor provider并直接组合 Module 08 导出的现有可靠性报告视图，Module 08 继续拥有该视图与 `/negotiation`，不得复制 UI 或形成反向导入。Playwright 附录不得修改配置或任何既有浏览器测试。获批精确文件以 Module 09 章程第9节为准，超出即暂停复审。

Module 09 的本地真实 CLI 由自有 `composition.py` 显式组合上述公共端口，不读取 Module 08 router 单例。费用门先于根 `.env` 加载；确认后 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL` 由既有 Settings 解析且进程环境优先，密钥永不进入持久化或审计。默认 command 负责批次状态、70/90执行、统计/报告/审计和资源关闭；根 `.env` 继续由既有 `.gitignore` 排除，不新增依赖或锁文件变化。

引擎（纯函数、可确定性测试）与智能体层（模型调用）物理分离；任何模型输出进入引擎前必须经 Pydantic 闭集校验。公共组合规则需要变化时，先做契约影响分析；不能在当前模块中越界修改前序模块内部文件。
