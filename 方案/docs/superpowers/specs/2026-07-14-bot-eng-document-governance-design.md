# 港链灵枢 BoT_eng 文档治理与模块边界修订设计

```text
Status: Awaiting Written Spec Review
Version: 0.1
Date: 2026-07-14
```

## 1. 修订目标

在不编写生产代码的前提下，将现有项目方案整理为可通过 BoT_eng 全局验证门的执行文档体系，使后续每个模块能够仅依赖全局文档、当前模块章程和已发布公共契约开始 OpenSpec 生命周期。

本次修订完成后应满足：

- `方案/docs/` 是本项目明确批准的文档根目录；
- `方案/docs/product.md` 是产品范围的唯一权威来源；
- 前后端和跨模块交互均有字段级公共契约；
- 每个持久化结构、公共类型和实现目录均有唯一模块所有者；
- 11 个模块均使用完整的 18 节章程；
- 直接依赖只指向前序模块且与实际调用一致；
- Module 00 可以在没有隐藏会话上下文的情况下进入 OpenSpec 设计阶段；
- Git、OpenSpec、累计 smoke 测试和人工实施审批门均被写入执行流程。

## 2. 输入来源与权威顺序

`方案/港航智能体方案.md` v2.2.1 是本轮补充业务内容的参考输入，不再作为拆分后的持续权威源。修订时采用以下优先级：

1. 用户在当前修订中明确确认的新决定；
2. `方案/docs/decisions.md` 中 D-001 至 D-022 及本轮新增决定；
3. 已通过交叉一致性检查的 `product.md`、`architecture.md`、`tech-stack.md`；
4. 原始 `港航智能体方案.md` 中未被后续裁决取代的业务事实和验收内容。

已知冲突示例：原方案写单智能体不可见 `ReferencePreferenceSet`，现行 D-005 要求单智能体可见。修订后必须保留 D-005，不能恢复旧口径。

## 3. 自定义文档根与启动提示

保留以下项目级布局：

```text
方案/docs/
  product.md
  architecture.md
  tech-stack.md
  progress.md
  decisions.md
  workflow-prompts.md
  contracts/
  modules/
  superpowers/specs/
```

新增持久决策，说明 `方案/docs/` 和 `product.md` 是对 BoT_eng 默认 `docs/PRD.md` 的项目级例外。所有相对路径、模块启动提示、OpenSpec 交接说明和进度文档统一使用 `方案/docs/...`，不得混用根目录 `docs/...`。

`workflow-prompts.md` 保存三类项目专用提示：全局验证、模块启动、模块实施。模块启动提示固定加载五份全局文档、当前模块文件、相关契约、Git 状态和 OpenSpec 状态，并在生成任务后停在人工审批门。

## 4. 公共契约设计

新增：

```text
方案/docs/contracts/
  README.md
  platform.md
  scenario.md
  engine.md
  run-api.md
  coordination.md
  event-parse.md
  reliability.md
  evaluation.md
```

### 4.1 契约最低内容

每份契约必须包含：

- `Status`、`Version`、契约所有者和消费者；
- 字段名、类型、必填性、取值范围、单位和空值语义；
- 请求与响应示例；
- HTTP 状态码和统一错误结构；
- 不变量、幂等性、排序和版本兼容规则；
- 对应的契约测试责任模块。

前后端交互不是另设一个重复的“前后端文档”，而是由 `run-api.md`、`event-parse.md`、`reliability.md` 和 `evaluation.md` 共同构成。FastAPI OpenAPI 和前端 TypeScript 类型在实现后必须通过契约测试与这些文档一致。

### 4.2 契约边界

- `platform.md`：健康检查、统一错误信封、ID、整数时间和版本字段规则；所有者 Module 00。
- `scenario.md`：场景摘要、资源日历、结构化覆盖参数和 `ScenarioSnapshot`；所有者 Module 01。
- `engine.md`：`ResolvedPolicy`、`RecoveryPlan`、`SimulationResult`、哈希和来源追踪；所有者 Module 02。
- `run-api.md`：运行创建、查询、列表、状态、`RunEvent` 和结果读取；所有者 Module 03。
- `coordination.md`：提案、冲突、候选、协商响应、选择和让步；按具体类型分别由 Module 04、05、06 所有，文件内必须逐类型标注。
- `event-parse.md`：事件解析请求、预览、警告和确认后参数；所有者 Module 07。
- `reliability.md`：SSE、`Last-Event-ID`、暂停恢复、checkpoint 和时延降级；所有者 Module 08。
- `evaluation.md`：评测启动、费用确认、评测记录和最新报告响应；所有者 Module 09。

## 5. 数据所有权

### 5.1 唯一所有者

| 模块 | 拥有的数据或持久化结构 |
|---|---|
| 00 | 公共错误与健康响应类型；无业务表 |
| 01 | 场景 JSON、资源日历、原始计划、`ScenarioSnapshot`、`snapshot_hash` |
| 02 | `ResolvedPolicy`、`RecoveryPlan`、`SimulationResult`、引擎来源追踪类型 |
| 03 | `runs`、`run_events` 和运行最终结果记录 |
| 04 | `agent_proposals`、`conflicts`、`candidate_sets`、`candidate_evaluations`、`reference_preference_sets` |
| 05 | `negotiation_responses`、`selected_options`、`decision_traces` |
| 06 | `concessions` |
| 07 | `ParsedEvent`；保持无状态，不新增持久化表 |
| 08 | `checkpoints.db` 中由 LangGraph 管理的 checkpoint；不直接拥有 `app.db` 业务表 |
| 09 | `evaluation_runs`、`evaluation_results`、评测报告记录 |
| 10 | 无持久化数据 |

场景定义只保存在版本化 JSON 中，不建立第二份 `scenarios` 数据库真相。运行创建时，Module 03 通过 Module 01 公共服务取得冻结快照，并在 `runs` 中保存不可变副本；快照类型语义仍由 Module 01 拥有。

### 5.2 跨模块访问

- 跨模块写入只能调用所有者公开的 service/repository 接口；
- Module 04、05、06、08 不得直接写 Module 03 的运行表，统一调用 `RunService` 和 `RunEventWriter`；
- Module 06 重新生成候选时调用 Module 04 的 `CandidateService`，不得直接写候选表；
- Module 09 通过发布的只读查询接口读取运行、候选和协商记录；
- 不采用未记录的直接跨模块 SQL 读取例外。

## 6. 文件所有权策略

模块默认只拥有以下命名空间：

```text
server/app/modules/<module>/
web/src/features/<module>/
tests/unit/<module>/
tests/integration/<module>/
tests/smoke/<module>/
```

Module 00 拥有根配置、应用入口、依赖锁文件和稳定的模块注册机制。后续模块通过自己目录内的 router/route descriptor 注册，不直接修改其他模块文件。确需改变公共组合规则时，必须暂停当前模块，以 Module 00 fix change 处理，或先修改公开契约并完成影响分析。

Module 04、05、06 的页面和图编排边界调整为：

- Module 04 只拥有提案、冲突和候选组件以及候选生成子流程；
- Module 05 拥有单轮协商子图、协调选择、重放和决策报告组件；
- Module 06 新建完整两轮协商组合图和让步/不可行组件，复用前序公开子图，不修改前序模块内部文件；
- Module 08 以可靠性包装器接入 checkpoint、SSE 和时限控制，不侵入修改业务节点实现。

## 7. 修订后的直接依赖

| 模块 | 直接依赖 |
|---|---|
| 00 | 无 |
| 01 | 00 |
| 02 | 00、01 |
| 03 | 00、01、02 |
| 04 | 00、01、02、03 |
| 05 | 00、02、03、04 |
| 06 | 00、03、04、05 |
| 07 | 00、01、03 |
| 08 | 00、03、05、06 |
| 09 | 00、01、02、03、04、05、06、08 |
| 10 | 00、03、04、05、06、07、08、09 |

`canonical_json_sha256` 和 `snapshot_hash` 归 Module 01，Module 02 复用基础规范化哈希计算策略、计划和指标哈希，消除 Module 01 对 Module 02 的反向引用。

## 8. 模块章程修订

11 份模块文件全部改为 BoT_eng 规定的 18 个固定章节。即使某模块没有前端、API 或数据库，也必须明确写“无 / N/A”，不得省略章节。

每份模块章程必须补充：

- 具体用户旅程；
- 前端、后端、服务和持久化边界；
- 唯一拥有的文件和目录；
- 指向 `方案/docs/contracts/*` 的公共契约；
- 直接依赖和未来消费者；
- 错误、边界和确定性结果；
- 模块测试、契约测试、集成测试和累计 smoke 测试；
- 实施阶段摘要和建议 OpenSpec change ID；
- 当前状态与真实开放问题。

同时裁决现有矛盾：

- Module 01 的不可行/资源紧张语义由 Module 02 引擎测试验证；Module 01 只验证 schema 和结构性前置条件；
- Module 04 补齐第三条船公司角色消融，并将“候选取舍不同”改成字段级断言；
- 无冲突不等于跳过三方评价，只有候选集合中存在唯一确定候选时才可直达选中；
- 同一 `action_id` 的多个让步使本轮让步集合整体校验失败，不采用“排序保留第一个”；
- 事件解析请求必须带 `scenario_id`，才能校验泊位和岸桥范围；用户确认保持前端状态，`POST /runs` 只接收最终结构化参数；
- Module 08 的中位时延验收至少基于 3 次真实模型冒烟，不再用单次运行声称中位数；
- “港区态势总览”由 Module 03 明确拥有。

## 9. Git、OpenSpec 与实施审批

本地项目使用 `main` 分支，远端为：

```text
https://github.com/TanB-eng/Intelligent-Agent-for-Port-.git
```

远端在设计时为空。本轮只建立本地仓库、配置 `origin` 并创建文档基线提交，不推送远端。

文档治理修订通过后初始化 OpenSpec。Module 00 使用 `module-00-project-setup` change。OpenSpec 生成 proposal/spec/design/tasks 后必须停止，向用户展示实施摘要并等待新的明确代码实施批准；本次文档修订批准不能替代 Module 00 的代码批准。

## 10. 验证方法

文档修订完成后执行以下只读或文档级检查：

1. 全项目不存在错误的根目录 `docs/` 路径引用；
2. 五份全局文档均有 Status 和 Version；
3. `contracts/` 中所有公共类型、端点和错误均有字段类型、版本和所有者；
4. architecture 所有权表与模块章程逐项一致；
5. 每个模块恰有 18 个必需章节；
6. 每个模块至少有一个拥有目录，或明确说明仅拥有文档交付物；
7. 依赖全部指向较小编号，无环且与直接调用一致；
8. 每项产品能力均有唯一模块所有者；
9. 每模块声明自己的 smoke 测试，并要求完成前运行累计套件；
10. Module 00 仅凭全局文档、契约和自身章程即可进入 OpenSpec，不存在未裁决阻塞项。

## 11. 非目标

- 本轮不编写前后端生产代码；
- 不运行 `/opsx:apply`；
- 不创建数据库迁移；
- 不改变已裁定的产品范围、评测口径或智能体数量；
- 不向 GitHub 推送提交；
- 不把原始方案中已被 D-001 至 D-022 推翻的旧表述重新写回权威文档。
