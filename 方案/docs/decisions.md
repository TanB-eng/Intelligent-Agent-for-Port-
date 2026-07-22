# decisions.md — 决策记录

```text
Status: Module 09 Planning
Version: 2.4
```

已定裁决不重开讨论;新会话处理任何模块前必读本文件。

---

**D-001 效率指标定位为非劣约束,不是主战场**
多智能体不承诺战胜单智能体的延误/成本;主要研究对象是接受度、异议消解、偏好保留、强制决策比例。理由:共识集合是候选全集的子集,协调者效率上限结构性 ≤ 单智能体;用效率当卖点会被自己的机制反噬。

**D-002 硬约束违规数是引擎不变量,不是成绩指标**
调度器从不输出违反硬约束的计划(违反即判不可行并丢弃)。UI 显示"约束校验通过"状态徽章,不显示"0 项违规"。

**D-003 严格偏好保留不含让步**
主动让步后被采纳不计入偏好保留,单独统计(applied_concession_count 等)。理由:单智能体无让步通道,把让步算满足会使跨策略对比口径偏向多智能体。

**D-004 保留语义按动作类型二分**
偏好型(SetBerthPreference、RequestCraneCount、SetCargoOrder、SetVesselPriority)= 最终策略**包含**原值;约束型(RequestStartWindow、AcceptDelay、ProtectCargoBatch)= 最终计划**满足**原始未放宽的约束。字面相等口径对约束型动作无定义,不采用。

**D-005 参考偏好集对单智能体可见（2026-07-14 用户确认）**
单智能体决策时看到同一份 ReferencePreferenceSet,在同源候选池上自由选择;其事后评价角色同样可见参考偏好集。理由:隔离"协作结构"这一个变量,避免信息量混杂;否则单智能体偏好保留率结构性趋零,头条指标沦为定义使然。

**D-006 协调者只能选已验证 option_id,组合选项从 MVP 删除**
组合需求必须由引擎生成新候选、重新验证并获得新 option_id。

**D-007 共识保护六槽位截断;max_candidates 进 engine_version**
三角色偏好最优 ×3 + 平衡 + 损失最优 + 序位和最优,去重后按效率序位和、policy_hash 补齐。调整 max_candidates(默认 6)即变更 engine_version,不得静默改变评测口径。黄金测试:主场景平衡候选截断后必须存活。

**D-008 n=3 重复不做显著性检验**
只报中位数、四分位区间(注明示意性)、场景内配对差值;不报 p 值。预算允许时头条场景可加到 5 次,但不得把 3 次包装成统计显著。

**D-009 单智能体与多智能体共用同一候选截断规则**
统一提案按动作类型归属映射到三角色后套用同一六槽位,保证两臂候选集经过同一漏斗,"仅协作结构不同"成立。

**D-010 55 秒软预算 / 85 秒硬预算**
55s 后不进第二轮、用当前可行候选走时间预算兜底;85s 进入 paused 并展示历史回放入口。这是"90 秒演示上限"的保障机制,不得删。

**D-011 兜底必须自我标注**
deterministic_fallback 必须展示 selection_mode、触发原因、反对角色、被覆盖异议,不冒充共识。

**D-012 指标全整数;比例展示层计算;零分母 N/A**
metrics_hash 只存整数计数(如 urgent_ontime_teu / urgent_total_teu);urgent_total_teu=0 显示 N/A,不参与跨场景平均。

**D-013 changed_berth_count 参照台风前原始计划**
不参照 FCFS(FCFS 只是对比策略之一,不充当成本参照系)。

**D-014 统一 DeepSeek 模型;审计记录实际模型版本**
deepseek-chat 无固定快照,审计必须保存响应元数据中的模型版本/日期;评测在短时间窗内完成,避免中途模型升级污染配对比较。

**D-015 单人串行开发;纵向切片固定在模块 03**
模块顺序即优先级;严格串行但不退化为分层——03(POST /runs → FCFS → 甘特图)必须在智能体层之前打通,让集成风险在早期暴露。

**D-016 防错靠测试锁定,不靠模块内"想全"**
每模块交付时以验收测试+黄金测试锁定行为;模块内只考虑模块文件写明的职责与边界;发现全局切分漏洞时停下更新全局文档,不在当前模块悄悄兜住;改进想法写入模块文件第 16 节,不当场做。

**D-017 不保存、不展示模型自由思维链**
只保存结构化动作、简短业务理由、证据引用、工具输入输出和校验记录;日志不记录密钥与完整提示词。

**D-018 云 API 不可用只播放明确标注的历史回放**
不伪造实时协商。

**D-019 空候选不变量**
collect_option_responses 只能在候选非空时执行;regenerate_candidates 之后的路径同样必须过空候选检查,空则 completed + feasible=false。

**D-020 两层消融分开验收**
CI 假模型消融证明"管道对提案敏感"(确定性、进 CI);真实模型消融证明"真实提案有业务价值"(赛前抽查、不进 CI)。两者不混为一谈。

**D-021 前端不硬编码业务数字;UI 文案守归因边界**
所有展示数字来自引擎返回值;智能体卡片区分"模型输出"与"引擎计算"(如:冲突由确定性冲突检测器识别,不写成事件智能体识别)。

**D-022 时间与人数不作为约束**
按模块串行推进,任何模块停下时系统都处于可运行状态;不设周为单位的排期承诺。

**D-023 使用 `方案/docs/` 作为项目文档根（2026-07-14 用户确认）**
本项目保留 `方案/docs/product.md`、`architecture.md`、`tech-stack.md`、`progress.md`、`decisions.md`、`contracts/` 与 `modules/`。这是对 BoT_eng 默认 `docs/PRD.md` 布局的项目级例外；所有项目提示和路径必须使用 `方案/docs/...`，不得混用根目录 `docs/...`。

**D-024 原方案只作为历史输入，拆分文档按关注点分别权威**
`方案/港航智能体方案.md` 用于补充业务背景、场景和验收信息，不再作为持续权威源。产品范围归 `product.md`，系统关系和数据所有权归 `architecture.md`，技术约束归 `tech-stack.md`，字段级公共契约归 `contracts/前后端对接文档.md`，模块边界归对应模块文件，持久裁决归本文件。冲突时先服从本文件，再修正其他文档。

**D-025 公共契约与跨模块访问规则**
前后端及跨模块公共字段以 `方案/docs/contracts/前后端对接文档.md` 为权威。每个公共类型和持久化结构只有一个所有者；跨模块写入必须通过所有者公开的 service/repository，禁止直接写其他模块表。跨模块读取也使用发布的只读接口，不采用未记录的直接 SQL 例外。

**D-026 模块实施采用 OpenSpec、人工审批和累计回归门**
每个模块使用唯一 OpenSpec change ID。proposal/spec/design/tasks 生成后必须等待用户明确批准，之后才能运行 `/opsx:apply` 或编写生产代码。模块完成前必须运行边界 diff、模块测试、受影响集成测试和全部前序 smoke 测试，并记录验证与归档结果。

**D-027 公共契约合并为单一前后端对接文档（2026-07-14 用户确认）**
原9份 contracts 文档合并为 `方案/docs/contracts/前后端对接文档.md`，目录中不再保留拆分副本，防止字段重复维护。合并只改变查阅与维护入口，不改变 Module 00–09 的类型、数据和服务所有权；所有者继续按文档章节和类型唯一标注。

**D-028 采用本机运行时,不强制升级 Node/Python（2026-07-20 实施前复核）**
Module 08 实施前重新执行 `node -v`/`npm -v`/`python --version`/`uv --version`，当前环境为 Node 22.23.1、npm 10.9.8、Python 3.11.9、uv 0.10.9；该结果取代 2026-07-14 记录的 Node 24.14.0/npm 11.9.0。继续以实际环境为准，`server/pyproject.toml` 的 `requires-python >=3.11` 不变。理由：现有技术栈和锁文件不依赖 Node 24 特有能力，前端基线测试/build/Playwright 将验证 Node 22.23.1 兼容性；不为追逐文档版本额外升级运行时。

**D-029 uv 项目使用 virtual-project 模式规避中文路径 editable 安装故障**
Python 3.11 在 Windows 中文仓库路径下启动时按本机 GBK 解码 site-packages 的 `.pth`，而 uv/Hatch editable 安装写入 UTF-8 绝对路径，导致解释器在导入 `site` 阶段因 `UnicodeDecodeError` 退出。`server/pyproject.toml` 因此设置 `[tool.uv] package = false`：uv 只同步锁定依赖，不自动 editable 安装本地项目；pytest 在各自 Module 00 owned test 目录的 `conftest.py` 中加入 `server/`，uvicorn 使用 `--app-dir server`。项目仍保留标准 Hatch wheel 配置，可显式构建/安装；该裁决保证两条既定命令在当前中文路径下原样可运行。

**D-030 Module 01 只声明结构性软需求，不作求解结论（2026-07-14 用户确认）**
`ScenarioSnapshot` 每船增加 `desired_recovery_window` 与 `desired_crane_count`，仅用于数据层断言窗口重叠及重叠的重开后区段中软需求整数和大于有效容量；两字段不参与调度，不代表硬约束，也不得推出 feasible、infeasible 或 scarcity。原始计划直接保存泊位、起止分钟和岸桥数；资源日历完整覆盖 `[0,4320)`，三个场景覆盖参数在冻结时编译进日历。`scenario_start_at` 仅作展示锚点并排除于 `snapshot_hash`，业务时间统一使用相对整数分钟。求解、可行性和资源紧张语义仍由 Module 02 唯一拥有。

**D-031 回归意图使用 Module 01 所有的外部 sidecar manifest（2026-07-15 用户确认）**
`server/data/scenarios/regression-manifest.json` 保存 conflict/no-conflict/scarcity/infeasible 预期语义，只供测试使用，不进入 `ScenarioSnapshot`、运行时或任何哈希。manifest 与30个场景同属 Module 01；Module 02 只拥有读取和验证它们的回归 harness。Module 02 先用自有手工夹具关闭规则覆盖，完成后再以独立 `module-01-scenario-enrichment` change 补齐30个真实场景与 manifest，目标分布为10 conflict、8 no-conflict、8 scarcity、4 infeasible；enrichment 完成后才进入 Module 03。

**D-032 规划范围固定为港口重开后4320分钟，先修 Module 01 日历（2026-07-15 用户确认）**
`reopen_minute=closure_minutes`，`horizon_end=closure_minutes+4320`，冻结后的泊位与岸桥日历必须完整覆盖 `[0,horizon_end)`。该裁决取代 D-030 中“固定覆盖 `[0,4320)`”这一范围条款，其余 D-030 边界继续有效。独立 `module-01-horizon-fix` 必须先同步契约第3节、日历编译和受影响的 `snapshot_hash` 黄金值；Module 02 可以先完成规划，但不得在该 fix 归档前实施。

**D-033 FCFS 默认策略与三类绑定性软约束唯一化（2026-07-15 用户确认）**
FCFS 使用 `policy_schema_version="1.0"`、`(eta_minute,vessel_id)` 船序、每船空泊位偏好、`min(2,max_crane_count)` 岸桥、`[eta_minute,horizon_end]` 开始窗口、null 延误上限、空保护批次、原始货序和空来源动作。空泊位偏好表示搜索全部兼容泊位的最早可行时隙，同一开始时刻取最小 `berth_id`；降容导致固定岸桥请求无解时 FCFS 如实不可行，不自动减桥。开始窗口、非 null 延误上限和受保护批次截止时间均为策略绑定约束，违反即候选不可行。

**D-034 Module 02 只计算效率指标，协调结果归 Module 05（2026-07-15 用户确认）**
单船延误为 `max(0,计划结束-original_end_minute)`；urgent 为截止时间非空批次；完成时刻等于截止时间仍准时；recovery 为最后结束减重开时刻；missed 为 total 减 ontime。模拟损失使用总延误、urgent missed TEU 和相对原始计划的换泊数。`SimulationResult` 删除协调指标，`metrics_hash` 只覆盖效率指标；Module 05 新拥有 `CoordinationOutcome`，避免不可由纯仿真输入重算的协调状态污染哈希。

**D-035 确定性输出排序、重放、版本与黄金更新门（2026-07-15 用户确认）**
`assignments` 按 `vessel_id`、批次完成按 `(vessel_id,sequence)`、不可行原因按 `(code,entity_type,entity_id)` 稳定排序；不可行原因使用封闭枚举和实体引用。`validate_plan` 是公共纯函数，`replay(snapshot,policy,expected_hashes)` 逐项返回三哈希匹配结果。初始常量为 `engine-1`、`metrics-1`：调度/策略/校验/平局/规划范围/策略或计划哈希载荷/`max_candidates` 变化递增 engine；指标定义/公式/边界/指标哈希载荷变化递增 metrics；同时影响则都递增；黄金输出完全不变的纯重构不递增。黄金测试固定人工推导的主场景 FCFS policy、计划、效率指标和三个 SHA-256 字面量，统一复用 Module 01 的 `canonical_json_sha256`。

**D-036 Module 02 回归 harness 固定 sidecar v1.0 语义（2026-07-15 实施对账）**
Module 01 后续拥有的 manifest 使用 `manifest_version="1.0"`、四键 `intent_counts` 和唯一 `scenario_id` 条目；意图闭集为 conflict/no-conflict/scarcity/infeasible，scarcity 另带正整数总延误阈值。Module 02 测试 harness 按场景 ID 排序并以 FCFS 验证：conflict 是可行但存在晚于 `max(ETA,重开)` 的资源等待，no-conflict 是可行且无此等待，scarcity 是可行且总延误达到阈值，infeasible 是无计划结果。该 sidecar 只进入测试，不进入快照、生产引擎或任何哈希。

**D-037 Module 03 采用异步 FCFS 纵向切片与受控依赖清单例外（2026-07-19 规划）**
Module 03 的 `POST /api/v1/runs` 在冻结并持久化快照后返回 `202 queued`，由模块内单写入队列驱动后台 FCFS，状态依次进入 running 和 completed/failed；`queued|running|paused` 共用数据库唯一 `active_slot=1`，终态置 null，从存储层保证单活动运行。Module 03 只执行 `strategy=fcfs`，`single_agent|multi_agent` 在其后续所有者接入前返回 `422 VALIDATION_ERROR`，不得提前实现模型或协调流程。根依赖清单/锁文件所有权仍归 Module 00；本模块经 OpenSpec 人工批准后仅可加入 tech-stack 已选定但尚未落锁的 SQLAlchemy、aiosqlite、ECharts 并机械更新四个精确清单/锁文件，不得修改平台入口、构建策略或无关依赖。

**D-038 平台挂载 smoke 断言壳层与挂载状态一致（2026-07-19 用户授权）**
Module 00 的平台挂载 smoke 对每个稳定 URL 统一断言页面 heading 与“平台主导航”可见，并以显式 `mounted` 布尔值断言回退文案“模块尚未挂载”的可见性：已挂载时不可见，未挂载时可见。测试不重复断言挂载模块的业务内容，业务旅程由对应模块自有 Playwright smoke 覆盖。每个后续模块首次接管平台挂载点时，须取得同类显式跨所有权授权，仅翻转对应条目的 `mounted` 值并保持其余 Module 00 文件不变。

**D-039 Module 03 发布窄口径 app.db 持久化网关（2026-07-19 用户确认）**
采用方案 A：Module 03 在既有 `RunService`/`RunEventWriter` 公共格局内发布 `AppPersistenceGateway`，只向拥有 app.db 自有表的后续模块提供共享 engine、session provider 和参与单写者队列的 `submit` 能力。gateway 不发布 `RunRow`、`RunEventRow`、Module 03 repository 或状态迁移方法，也不授权直接访问 `runs`/`run_events`；运行写入仍只经过 `RunService`，事件写入仍只经过 `RunEventWriter`。Module 04 首个消费该端口，只能初始化和写入 `agent_proposals`、`conflicts`、`candidate_sets`、`candidate_evaluations`、`reference_preference_sets`，并以静态边界扫描和集成测试锁定。实施时允许对 Module 03 `service.py`/`router.py` 做发布该端口所需的最小跨所有权适配，但不得改变 HTTP、FCFS、表结构或状态机。理由：保持共享 SQLite 单写者不变量且改动半径最小；不采用把 DB 基础设施上提 Module 00 的方案 B，避免同时重开两个已归档模块。

**D-040 Module 05 拥有兜底算法，Module 06 拥有让步后的调用编排（2026-07-20 已实施并验证）**
Module 05 发布单轮评价、共识选择、确定性最小遗憾算法和可截获的 `no_consensus` 分支；其当前可运行纵向切片在无共识时直接调用该兜底。Module 06 不复制或改写兜底排序，而是在 `no_consensus` 后拥有“先让步、重生成、第二轮，再调用兜底”的组合决策。既有运行契约已最小启用 `multi_agent`，并由 `RunDetail` 组合 Module 05 所有的响应、协调结果和追踪 read model；Module 05 仍不得直接访问 `runs`/`run_events`，不得新增 HTTP 路由。实施仅使用获批的五个 Module 03 公共边缘文件和 D-038 两个挂载断言翻转，`runner.py`、Module 03 表结构、FCFS 语义和 HTTP 路径未改。

**D-041 Module 04 发布唯一公共运行时构造 factory（2026-07-20 已实施并验证）**
Module 04 在包根唯一发布异步 `create_candidate_runtime(gateway, events, proposal_model)`，由其内部私有 `ProposalCandidateRepository` 初始化自有 metadata，并只返回公开 `ProposalService`、`CandidateService` 实例。该 factory 是后续模块构造 Module 04 运行时的唯一公共路径；`ProposalCandidateRepository`、行模型和持久化子模块继续私有，消费方不得直接导入或绕过 factory。此为 Module 04 合同缺口修复，模式与 D-039 相同；跨所有权实现仅修改 `server/app/modules/proposals_candidates/__init__.py`，既有 Module 04 完整 unit/integration 套件 29/29 通过，未改变其他 Module 04 类、函数、语义或测试。

**D-042 Module 06 通过高优先级组合 provider 接管两轮协调（2026-07-20 已实施并验证）**
Module 03 以唯一最高优先级选择策略 provider：Module 05 priority5、Module 06 priority6，最高并列失败；前序模块不导入 Module 06。Module 06 组合 D-041 `CandidateService`、Module 05 单轮/共享 finalizer/既有兜底和自有原子让步，最多两轮、一个批次、一次重生成；原始 `ReferencePreferenceSet` 继续用于严格评分。Module 06 成为 `/negotiation`、`/reports` 唯一 descriptor provider并复用 Module 05 视图；RunDetail 未发布 Module 04 完整 workspace，因此只展示已发布的集合 lineage ID，不伪造候选卡片。D-038 mounted 状态、HTTP 路径、兜底排序和 Module 02 三哈希均未改变。

**D-043 后续组合只经 Module 04/05 公共 factory，确定性冲突可在同一运行复用（2026-07-20 已实施并验证）**
Module 04 `CandidateService.generate_with_diagnostic` 保留首轮空集合的确定性诊断；同一运行第二轮若检测到完全相同的 `conflict_id`、run 和 payload，Module 04 repository 幂等复用该冲突，异 run/异 payload 冲突仍失败。Module 05 包根发布 `create_consensus_service(gateway)` 和 `ConsensusService.read_bundle`，Module 06 不构造 `ConsensusRepository`。四个 manifest `infeasible` 条目仍只表示 D-036 的 FCFS 回归意图；Module 06 的全候选空分支用显式关闭全部已发布泊位的合法覆盖验证，不把 manifest 标签误解为所有候选算法必然无解。

**D-044 Module 07 通过窄 render port 静态接管 `/scenarios` 组合（2026-07-20 已实施并验证）**
Module 03 保留 `ScenarioConsole`、override 表单、确认状态、运行提交和 `/overview` descriptor 的所有权，并发布 `ScenarioConsoleEventExtension`：只向后序 renderer 提供当前场景/模板、draft overrides 和原子 `applyDraftOverrides` 回调；该回调同时替换 draft 并使确认失效。Module 07 成为 `/scenarios` 唯一 descriptor provider并传入事件解析 renderer；Module 03 不导入 Module 07，避免反向依赖。预览本身不改表单，最终仍由 Module 03 的 `POST /runs` 校验/冻结。选择该静态交接是因为它复用现有页面且只需两个前序前端边缘；不复制场景控制台，不新增全局路由或通用插件框架，也不让两个模块注册重复 mount。

Module 07 的边界审计 smoke 固定比较其自身实施起点 `ba523de` 至归档提交 `78ad789`；后续模块经批准的跨模块清单或锁文件修改不得被追溯误判为 Module 07 边界违规，其余 forbidden-token、单挂载和依赖文件不相交断言保持不变。

**D-045 Module 08 以可靠性包装器接管运行执行，不取得 app.db 所有权（2026-07-20 规划裁决）**
Module 08 直接依赖 Module 00/03/05/06：使用 Module 00 的结构化模型传输，使用 Module 03 的运行/事件 service、单写者和 provider 注册，使用 Module 05 的公开选择/最终化与时间预算兜底，使用 Module 06 的完整两轮图。Module 05 单独一项不能代表这些依赖。Module 08 以 priority 8 注册 `multi_agent` 可靠 executor/read model，并以 `checkpoints.db` 保存阶段游标和脱敏审计；`runs`、`run_events`、WAL 和 app.db writer 仍归 Module 03，禁止直接 SQL 或行模型访问。

为满足“恢复不得重算已完成节点”，Module 06 保持完整图业务语义并发布窄 continuation port（可注入可靠模型客户端、阶段完成 hook、恢复游标），Module 03 发布按 seq 事件读取/订阅和原子暂停/排队恢复端口。Module 08 不复制 Module 06 业务节点、不重写 Module 05 兜底，不导入任何前序 repository/行模型。前端采用静态 `/negotiation`、`/reports` descriptor 交接，Module 06 视图仍归 Module 06，Module 08 只提供可靠性外壳。任何超出已批准共享边缘的实现需求必须暂停并重新审批。

依赖审计确认当前 `server/pyproject.toml`/`uv.lock` 只有 aiosqlite/SQLAlchemy，没有技术栈已声明的 SQLite checkpointer。Module 08 经 tasks 人工批准后可在 Module 00-owned `server/pyproject.toml` 唯一新增 `langgraph-checkpoint-sqlite>=3.1,<4` 并机械更新 `server/uv.lock`；不转移清单所有权，不允许其他 Python/npm 依赖或构建变更。

实施前结构审计确认 Module 03 的 `RunDetail` 是 `extra="forbid"` 闭集 Pydantic model；因此 D-045 的只读状态组合面明确包含 `server/app/modules/run_api_frontend/models.py` 及直接 `test_models.py`，仅允许追加带安全默认值的 Module 08 可靠性字段。不得修改/删除任何既有字段、`RunSummary`、状态/策略/选择枚举、schema、route 或依赖。该做法沿用 Module 05/06 在 Module 03 read model 上声明自有只读字段的既定模式，不转移 Module 03 表或模型所有权。

实施验证补充：FastAPI 合并各模块 router lifespan 时，后序 Module 08 recovery lifespan 可能先于 Module 03 lifespan 进入。Module 08 因此只调用幂等的公共 `RunService.start()` 后再做 queued/running 扫描，不直接初始化或查询 Module 03 表；Module 03 仍拥有数据库、writer、worker 与最终 shutdown。该顺序规则由完整 Playwright 多后端启动回归锁定。

**D-046 Module 09 使用四项窄受控边缘完成本地同源评测（2026-07-21 用户确认）**
Module 09 获准使用四项受控共享边缘。第一，Module 03 发布仅供本地 CLI 的 `EvaluationRunPort`，让评测运行复用所有者的冻结、`runs`、`run_events`、状态转换和单写者，但 `active_slot` 全程为 null、并发最多2且不经过 HTTP worker；普通 HTTP 单活动锁、既有五个 API、错误码和测试断言不变。Module 09 不取得 app.db、行模型、session、WAL 或直接 SQL 权限，批次关联只保存在自有 `evaluation_results`。

第二，Module 06 runtime 只增加可选 `reference: ReferencePreferenceSet|null` 与 `repeat_index=0` 参数。未注入时继续执行现有 `collect_and_validate(..., repeat_index=0)`，模型调用、ID、事件、持久化和返回值必须逐字节一致；注入时只复用已持久化且 scenario/snapshot/repeat/提案运行归属一致的参考集，不改变候选、两轮、让步、空集合、兜底、重放或哈希语义。

第三，Module 08 `ReliabilityRunner` 纯加法发布本地 `run_evaluation`，复用现有 checkpoint、可靠模型客户端、重试/修复账本、55/85秒预算和脱敏模型审计，并把同源上下文转发给 Module 06。既有 `__call__(run_id,snapshot)`、priority8 注册、SSE/resume/replay router 和 HTTP 签名不变。评测通过 `runner.py` 与包根显式构造，不读取 router 私有 `_runner`；因此 `server/app/modules/reliability/router.py` 和 `tests/unit/reliability/test_router.py` 不在本裁决授权范围，若以后确有需要必须另行申请。

第四，`/reports` 按 D-044/D-045 已验证的单向静态组合模式从 Module 08 交接给 Module 09。Module 09 成为唯一 descriptor provider，直接组合 Module 08 导出的现有可靠性报告视图并增加评测总览；不复制可靠性/协商/报告实现，不修改 `/negotiation`，不形成前序模块反向导入。

评测执行总数固定为10场景×（FCFS1+单智能体3+多智能体3）=70。FCFS 每场景只执行一次，但分别对三个 repeat 的唯一参考集评分；同一 `(scenario,repeat)` 的三臂评分必须具有相同 `snapshot_hash` 与 `preference_set_hash`。无 `--confirm-cost` 绝不构造或调用真实模型；假模型零费用全流程可无确认运行。真实阶段缺少 `LLM_API_KEY` 时只记录 skipped/not-run，不伪造结果、费用或时延。

**D-046 附录：Module 04 参考集纯读校验边缘（2026-07-21 用户确认）**
为避免 Module 06 越过 D-041/D-046 访问私有 repository，批准仅修改 `server/app/modules/proposals_candidates/candidate_service.py` 与 `tests/unit/proposals_candidates/test_candidate_service.py`：`CandidateService` 纯加法发布 `get_reference_set(id)`，只委托既有 repository 读取。存在时返回持久化的完整值，缺失时明确返回 `None`，不得构造默认值；读取零写库、零缓存状态变更、零事件和其他副作用，既有方法签名、行为及测试断言不变。Module 06 注入路径必须先用该端口确认持久化实体与注入值完全相等，并核对 scenario/snapshot/run/repeat；任何缺失或不匹配均在候选、响应、让步、选择和事件等所有后续写入前失败。此附录不授权 Module 06/09 访问 Module 04 repository、行模型、session 或表。

**D-046 附录：Module 09 Playwright add-only 验收边缘（2026-07-21 用户确认）**
为恢复 `/reports` 静态交接的浏览器验收证据，批准只新增 `web/tests/smoke/evaluation/evaluation.spec.ts`。该文件可覆盖现有可靠性报告与评测总览组合、latest 成功、404 空态、N/A、模型证据边界、服务端结论和无 p 值文案；不得修改 Playwright 配置、任何既有浏览器测试、生产代码、依赖或锁文件。此测试边缘不转移 `web/tests/smoke/` 所有权，任何第二个新文件或既有文件改动均须重新申请。

**D-047 Module 09 默认真实 CLI 使用根 dotenv 与显式本地组合（2026-07-21 用户确认）**
归档前审计发现 `cli.main()` 仅支持测试注入 factory，未接通可执行的默认真实 client/runner。批准在 Module 09 owned path 内增加 `composition.py`、单智能体 OpenAI-compatible 适配器和报告装配，并由 CLI 在 `--confirm-cost` 通过后加载仓库根 `.env`。进程环境覆盖 `.env`；连接配置仅为 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`，Key 不得进入 JSON、日志、报告、审计或 Git。根 `.gitignore` 已包含 `.env`，因此不得为此修改依赖、锁文件或忽略规则。默认组合只使用 Module 03/04/06/08 已发布公共端口，完成批次状态、70运行/90观察、统计、不可变报告、脱敏审计与资源关闭；明确禁止读取 `reliability/router.py` 私有单例、直接访问前序表或新增远程启动 API。
