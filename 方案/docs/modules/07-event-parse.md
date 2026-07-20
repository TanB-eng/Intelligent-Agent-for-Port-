# 07-event-parse — 事件研判与用户确认

## 1. 模块目标

在现有场景控制台中提供带场景边界的自然语言事件解析预览，使用户能够辨认、修改并明确确认模型建议，再由 Module 03 的既有运行 API 使用最终结构化参数创建运行。

本模块只有一个业务目标：把不可信自然语言转换为**非持久化、可复核的 `ScenarioOverrides` 建议**。它不把模型输出提升为运行事实，也不改变推演、调度或协调语义。

## 2. 负责功能

- `TYPHOON_CLOSURE` 唯一事件类型及 `ParsedEvent` 公共类型；
- `POST /api/v1/events/parse` 和 `EventParseService`；
- 以 `scenario_id` 加载 Module 01/03 已发布的场景边界，约束关闭泊位、封港分钟和可用岸桥数；
- 将原始事件文本作为不可信数据送入 Module 00 结构化模型客户端，执行 JSON 闭集校验，并在同一 8 秒阶段预算内至多进行一次重试或定向修复；
- 解析建议、警告、模型版本和提示词版本的展示；
- 将建议应用到 Module 03 场景控制台的 draft overrides，并使既有确认状态失效；
- 防止较旧请求、已取消请求或旧场景响应覆盖当前表单；
- 模型不可用时保留现有结构化表单，使用户仍可手工确认并启动运行。

## 3. 明确不负责

- 不创建运行、不调用调度/仿真/冲突/候选/共识/让步流程；
- 不拥有或修改 `runs`、`run_events`、场景数据、快照、协调数据或任何数据库表；
- 不保存解析结果、原始提示词、完整模型响应或前端确认状态；
- 不增加 `parse_id`、`confirmed`、服务端草稿或解析历史；
- 不支持 `TYPHOON_CLOSURE` 之外的事件类型，不从文本生成船舶、货物、成本、优先级或运行策略；
- 不改变 `POST /api/v1/runs`、FCFS/多智能体策略、运行状态机、SSE、checkpoint、55/85 秒预算或历史回放；
- 不让事件研判智能体声明冲突、可行性、延误、成本或优化结论；
- 不复制 Module 03 场景控制台、表单、运行客户端或 `/overview` 页面。

## 4. 用户旅程

1. 用户在 `/scenarios` 选择场景，Module 03 加载场景模板和允许的 override 范围。
2. 用户可直接填写结构化表单，也可输入 1–1000 字自然语言事件并点击解析。
3. Module 07 返回标注为“模型建议”的结构化预览和警告；解析过程不改变当前表单。
4. 用户点击“应用建议”后，建议替换 draft overrides，Module 03 既有确认状态立即失效。
5. 用户继续修改并执行 Module 03 既有的明确确认动作；只有已确认的当前 draft 才能提交。
6. Module 03 通过 `POST /api/v1/runs` 再次校验并冻结最终 overrides。解析后切换场景、晚到响应或场景数据变化均不能绕过该校验。
7. 若模型超时、限流或不可用，UI 保留原 draft，用户可关闭错误提示后直接填写、确认并启动运行。

## 5. 前端页面/组件

本模块拥有 `/scenarios` 内的事件文本输入、解析命令、加载/错误状态、建议与警告预览、“应用建议”动作和模型归因展示。确认控件、override 表单和创建运行命令仍由 Module 03 拥有。

采用静态组合交接，不新增全局路由或通用插件框架：

- Module 03 在 `ScenarioConsole` 发布窄口径 `ScenarioConsoleEventExtension` render port，提供当前 `scenario_id`、场景模板、draft overrides，以及原子应用 draft 并使确认失效的回调；该端口不导入 Module 07。
- Module 07 成为 `/scenarios` 的唯一 route descriptor provider，组合 Module 03 的 `ScenarioConsole` 与 Module 07 的事件解析 extension。
- Module 03 保留 `ScenarioConsole`、表单、运行提交和 `/overview` descriptor 的所有权；Module 07 不复制这些实现。
- 回滚时移除 Module 07 descriptor/extension 并恢复 Module 03 的 `/scenarios` descriptor，即可恢复原 FCFS 场景控制台。

## 6. 后端 API

本模块唯一拥有 `POST /api/v1/events/parse`。请求必须包含 `scenario_id` 和去首尾空白后 1–1000 字的 `event_text`；响应为 `ParsedEvent`，并回显 `scenario_id` 以支持前端关联当前选择。

成功返回 `200`；空文本、超长文本、未知泊位、越界数值、额外字段或修复后仍非法返回 `422 VALIDATION_ERROR`；场景不存在返回 `404 NOT_FOUND`；阶段预算耗尽、429 或模型传输失败返回 `503 MODEL_UNAVAILABLE`。所有错误使用平台 `ApiError`，不得新增平行错误形状。

## 7. 服务/业务逻辑

`EventParseService` 的固定顺序为：

1. 先做请求长度与闭集校验；
2. 经公开场景服务读取当前场景模板/允许范围，未知场景在模型调用前返回 404；
3. 构造版本化、最小化的 JSON schema 提示，并把原始文本明确包裹为不可信数据；
4. 调用统一 DeepSeek JSON mode；整个阶段最多两次模型调用，第二次只能是传输重试或针对首个非法输出的定向修复；
5. 使用 Pydantic `extra="forbid"` 校验事件类型、全部字段和场景实体/数值范围；
6. 返回规范化的 `ParsedEvent`，不写数据库、不创建运行、不触发主图。

模型未提及的 nullable 数值使用 `null` 并给出 warning；未提及关闭泊位时使用空数组并给出 warning，不能臆造泊位 ID。提示注入只能影响不可信文本内容，不能改变 schema、事件闭集或场景边界。

## 8. 本模块拥有的数据表/数据结构

- 唯一拥有：`ParsedEvent`、Module 07 内部模型输出草稿类型、提示词版本常量。
- 复用但不拥有：`ScenarioOverrides`、`ScenarioTemplateView`、`ApiError`。
- 持久化：无数据库表、无文件型运行数据、无 parse history。
- 前端状态：解析请求和预览仅存在于组件内存；确认事实继续由 Module 03 的场景控制台本地状态拥有。

## 9. 本模块拥有的文件和目录

默认 owned paths：

- `server/app/modules/event_parse/`
- `web/src/features/event_parse/`
- `tests/unit/event_parse/`
- `tests/integration/event_parse/`
- `tests/smoke/event_parse/`
- `web/tests/smoke/event_parse.spec.ts`

规划/契约 owned scope：

- `方案/docs/modules/07-event-parse.md`
- `方案/docs/contracts/前后端对接文档.md#module-07-event-parse`
- `openspec/changes/module-07-event-parse/`

需在人工实施批准中逐项授权的受控前序兼容边缘：

- `方案/docs/contracts/前后端对接文档.md#module-03-run-api`：只增加 Module 03 所有的前端组合端口，契约所有权不转移；
- `web/src/features/run_api_frontend/ScenarioConsole.tsx`：只增加窄 render port 与原子 `applyDraftOverrides` 回调，不改变表单/POST 语义；
- `web/src/features/run_api_frontend/routes.tsx`：只把 `/scenarios` descriptor 交给 Module 07，继续保留 `/overview`；
- 上述两个 Module 03 文件的既有同目录单测：只更新公开端口与 descriptor 所有权断言。

除共享契约/全局治理文档和上述批准边缘外，不修改 Module 00–06 实现、测试、依赖清单或锁文件。

## 10. 公共契约

本模块拥有 `方案/docs/contracts/前后端对接文档.md#module-07-event-parse`：`ParseEventRequest`、`ParsedEvent`、解析错误和确认语义。

本模块只消费：

- 第 3 节 `ScenarioOverrides`、场景实体/范围语义和快照边界；
- 第 5 节 `ScenarioTemplateView`、`POST /runs` 的最终校验/创建语义，以及 Module 03 所有的原子 `ScenarioConsoleEventExtension` 前端组合端口；
- Module 00 平台提供的既有 `ApiError` 和结构化模型客户端，不扩展其契约。

解析 API 的建议不是运行命令。`POST /runs` 始终以用户最后明确确认的结构化表单为唯一输入，并负责最终场景校验和快照冻结。

## 11. 依赖的前序模块

- Module 00：结构化模型客户端、`ApiError`、后端/前端自动发现基础；
- Module 01：场景实体、`ScenarioOverrides` 语义和公开场景服务；
- Module 03：场景模板 read model、`ScenarioConsole` 组合端口、确认/运行提交和 Run API。

依赖方向均为 `07 → 00/01/03`。Module 03 只接受 renderer/callback 参数，不导入 Module 07，因此无循环；Module 02/04/05/06 均不是直接依赖。

## 12. 依赖本模块的后续模块

- Module 10 的演示第一拍直接依赖本模块的自然语言解析和确认路径。
- Module 08 可为后续运行提供可靠性能力，但不接管本模块的运行前解析，也不是本模块前置依赖。
- Module 09 不直接消费解析结果；评测继续使用冻结快照。

## 13. 错误和边界情况

- 空白或超过 1000 字：422，模型不调用；
- 未知场景：404，模型不调用；
- 未知/重复泊位、封港分钟小于 0 或大于 1440、岸桥为 0/99/超过场景容量、额外字段、错误事件类型：定向修复一次，仍非法则 422；
- 模型缺少信息：允许的 nullable 字段为 null，泊位为空数组，并显示逐项 warning；
- 提示注入、要求生成其他事件/实体/指标：作为普通文本处理，闭集外输出拒绝；
- 超时、429、传输错误或阶段预算耗尽：503，保留当前表单并允许手工路径；
- 连续点击解析：取消或忽略旧请求，只允许最新 request token 更新预览；
- 解析期间切换场景：旧场景响应丢弃，不得应用；
- 解析成功后更改场景或应用建议：确认状态失效，必须重新确认；
- 用户未点击“应用建议”：预览不得静默改写表单；
- 用户未确认当前 draft：Module 03 既有提交按钮继续禁用，不创建运行；
- 场景在解析后变化：`POST /runs` 最终校验失败时按 Module 03 的 404/422 显示，不复用旧建议绕过。

## 14. 测试方法

- 后端 unit：请求预检、场景约束、正常 JSON、缺失信息 warnings、幻觉实体、越界/额外字段、提示注入、一次修复成功/失败、一次传输重试、8 秒预算、无持久化副作用；
- API integration：200/404/422/503 的精确 `ApiError`、回显 `scenario_id`、`extra="forbid"`、调用次数上限，以及解析前后 runs/run_events 数量不变；
- 前端 Vitest：预览不改表单、应用建议后确认失效、手工修改覆盖建议、旧请求/旧场景响应丢弃、错误码分支、模型不可用保留表单；
- Playwright：`解析 → 应用 → 修改 → 确认 → POST runs`，以及 `503 → 手工表单 → 确认 → POST runs` 两条高价值路径；
- 累计回归：完整运行 Module 00–07 backend smoke、全部前端 Vitest、production build、现有 11 条加 Module 07 新增路径后的完整 Playwright suite，以及 Module 02 golden oracle；
- 边界审计：从实施起点执行 `git diff --name-only`，只允许第 9 节 owned paths、共享文档/OpenSpec artifacts 和明确批准的三个 Module 03 测试/实现边缘类别。

真实 DeepSeek 只做赛前受控冒烟，不进 CI；CI 使用可编排的假模型。

## 15. 验收标准

- 仅接受 `TYPHOON_CLOSURE`，输出字段严格闭集，`scenario_id` 能约束泊位和岸桥范围；
- 正常解析返回契约完整的 `ParsedEvent`，实际 `model_version` 和固定 `prompt_version` 可审计；
- 单次解析阶段最多两次模型调用，第二次只用于一次重试或一次定向修复；
- 解析 API 不创建运行、不写数据库、不含 `parse_id`/`confirmed`；
- 预览不自动改表单，只有“应用建议”才替换 draft，且随后必须重新确认；
- 晚到响应和切换场景不会污染当前表单；
- `POST /runs` 保持最终结构化校验权，显式表单值覆盖模型建议；
- UI 明确标注“模型建议”，不把冲突、可行性或指标归因于事件智能体；
- 云 API 不可用时返回 503 且不阻止结构化表单运行；
- Module 03 通过 render port 接受 Module 07 组合，无前序模块反向导入、无重复 `/scenarios` descriptor；
- 模块 unit/integration/frontend 测试、两条新 Playwright 路径、全部累计 smoke、build 和 Module 02 golden oracle 通过；
- ownership diff 无未解释路径，现有两项文档删除和未跟踪工作树项目保持原样。

## 16. 实施阶段摘要

OpenSpec change：`module-07-event-parse`。建议阶段：

1. 锁定 Module 07 HTTP/类型契约与 Module 03 窄前端组合端口；
2. 以测试驱动完成解析模型、提示词、服务、边界校验和一次重试/修复；
3. 发布 parse router 并完成 API/无副作用集成测试；
4. 完成事件解析 extension 与 `/scenarios` descriptor 静态交接；
5. 完成前端状态/race/error 测试、两条 Playwright 路径、累计回归和边界审计。

OpenSpec `tasks.md` 是实施任务的唯一权威；本节只记录稳定阶段边界。

规模门：本模块预计只新增一个无状态后端 service/router 纵向切片、一个前端 extension/descriptor 纵向切片、五个 owned 实现/测试根和两个前序前端兼容边缘；无表、迁移、依赖或状态图。若实施需要第三个前序模块实现边缘、新公共路由、数据库表或复制 ScenarioConsole，应停止并拆分/修订 change，而不是扩大本模块。

## 17. 当前状态

已于 2026-07-20 通过获批 OpenSpec change `module-07-event-parse` 完成实施、累计回归和等价 `/opsx:verify`。最终证据：Module 00–07 unit+integration `16/53/126/17/31/27/30/23 passed`，累计 backend smoke `13 passed`，Module 02 golden `5 passed` 且三哈希未变，frontend Vitest `21 files / 70 tests passed`，production build `2085 modules transformed`，完整 Playwright `13 passed`；真实 DeepSeek 因未配置凭据按约定未运行。change strict validation `1/1`、全库 strict validation `25/25`、CodeGraph `259 files / 2,719 nodes / 5,676 edges` 且索引最新，ownership diff 未解释路径为0。

当前状态为 **Archived — Handoff Complete**。OpenSpec change 已于 2026-07-20 同步并归档为 `openspec/changes/archive/2026-07-20-module-07-event-parse/`；`event-parse-api`、`event-parse-frontend` 已成为稳定 specs，`fcfs-run-frontend` 已同步本模块的 descriptor 交接和窄 render-port 要求。当前无 active change，Module 08 未在本上下文启动。

## 18. 开放问题/后续事项

无实现、验证或归档阻塞。新增事件类型、服务端解析历史或新的全局页面必须另开 change，并先修改 product、architecture、公共契约和 decisions。Module 08 应在新上下文中从最新全局文档和已发布契约启动。
