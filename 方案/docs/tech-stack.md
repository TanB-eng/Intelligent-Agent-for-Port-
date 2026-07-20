# tech-stack.md — 技术栈与实现约束

```text
Status: Approved for Module 00
Version: 1.2
```

## 一、前端 `web/`

| 选择 | 理由 |
|---|---|
| Node.js 22.23.1 + npm 10.9.8 | 固定前端运行时（2026-07-20 Module 08 实施前重新实测），使用 `package-lock.json` 保证依赖可复现 |
| React + TypeScript + Vite | 生态成熟,类型与后端 Pydantic 契约对齐 |
| Ant Design | 控制台/表单/时间线组件开箱即用 |
| ECharts | 甘特图、指标卡、对比图 |
| Vitest | 组件与逻辑单测 |
| Playwright | 端到端演示路径测试 |

前端只渲染引擎返回值,**不得硬编码任何业务数字**(演示数字必须来自真实运行记录)。UI 文案守归因边界:每处展示区分"模型输出"与"引擎计算";硬约束展示为"约束校验通过"状态徽章,不写"0 项违规"。

## 二、后端 `server/`

| 选择 | 理由 |
|---|---|
| Python 3.11 + uv 0.10.9 + FastAPI | `pyproject.toml`(`requires-python >=3.11`)/`uv.lock` 固定后端依赖，单机单进程托管前端静态构建产物 |
| LangGraph | 有状态智能体编排,自带 SQLite checkpointer |
| Pydantic v2 | 全部数据契约与结构化输出闭集校验 |
| SQLAlchemy + SQLite | 单机持久化,无外部依赖 |
| pytest | 单元/编排/接口测试 |

## 三、模型层（DeepSeek）

```env
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=（仅存后端环境变量,日志不得记录）
LLM_MODEL=deepseek-chat
```

五个智能体统一使用同一模型,保证评测公平(D-014)。实现注意:

- **JSON mode**:所有智能体调用开 `response_format: json_object`,提示词内必须出现"json"字样并内嵌 schema;Pydantic 校验失败允许一次定向修复;
- **temperature=0**:仅用于减少波动,不作为逐次可复现保证;
- **无固定快照**:`deepseek-chat` 指向最新版,审计记录必须保存响应元数据中的实际模型版本/日期;评测集中在尽量短的时间窗内跑完;
- **峰值时延**:国内晚间高峰延迟波动明显,接入后第一件事是实测各阶段延迟,据此调阶段时限与提示词长度;时延预算见 architecture.md 第十五节;
- 日志不得记录密钥、完整提示词或模型思维链。

## 四、持久化

两个 SQLite 文件:

- `app.db`:场景、运行、审计事件——`journal_mode=WAL`、`busy_timeout=5000`、`foreign_keys=ON`,所有写操作进入单一 `asyncio.Queue` 写入器,SSE 与查询使用独立只读连接;
- `checkpoints.db`:LangGraph checkpoint,由单一 checkpointer 连接管理。

事件采用追加式写入。系统单进程、同一时刻只允许一个活动推演,不引入 Redis、Celery 或消息队列。

## 五、测试策略

- **假模型优先**:全部集成测试用假模型(固定提案/超时/非法 JSON/未知实体/无共识等剧本)完成后,才接真实模型;
- **契约录制回放**:真实模型结构化输出采用 VCR/cassette 式录制回放,本地挡 schema 漂移,不进 CI;
- **黄金测试**:调度公式、canonical 哈希、截断规则各固定至少一个人工可复算的黄金样例与预期 SHA-256;
- **真实模型测试**不进持续集成,只做赛前受控冒烟与完整彩排;
- **两层消融分开**(D-020):CI 假模型消融证明管道对提案敏感;赛前真实模型消融证明真实提案有业务价值。

## 六、部署与边界

- 最终构建:FastAPI 托管 `web/` 构建产物,提供单命令启动;
- 默认只监听 `127.0.0.1`,无鉴权;首版不支持局域网公开部署;
- 云 API 完全不可用时只允许播放明确标注的历史运行记录;
- 项目骨架形成后执行 `codegraph init -i` 建立代码索引。

## 七、跨切面工程约束

- **鉴权与权限**：MVP 仅监听 `127.0.0.1`，无远程用户和多租户，明确不实现鉴权；若改为局域网或公网部署，必须先新增鉴权模块和威胁模型。
- **错误契约**：全部 HTTP 错误使用 `方案/docs/contracts/前后端对接文档.md#api-error` 的 `ApiError`，前端按 `error.code` 分支，不解析错误文本。
- **日志**：使用结构化操作日志与追加式 `RunEvent`；不得记录 API 密钥、完整提示词、模型自由思维链或未脱敏原始响应。
- **数据库变化**：开发期 `app.db` 和 `checkpoints.db` 可由版本化 schema 重建，首版不引入 Alembic；一旦存在不可丢弃运行记录，必须先新增迁移工具和兼容决策，禁止静默改表。
- **环境变量**：`.env.example` 仅提供变量名和安全示例；真实密钥只在后端进程环境中加载。
- **公共类型**：Pydantic/OpenAPI/TypeScript 必须与 `方案/docs/contracts/前后端对接文档.md` 一致，字段变更先改对应章节并做消费者影响分析。

## 八、开发流程工具

- Git 默认分支 `main`，模块工作使用独立分支或隔离 worktree；
- OpenSpec 是每个模块的变更执行引擎，change ID 采用 `module-<nn>-<name>`；
- proposal/spec/design/tasks 生成后必须等待用户实施批准；
- 每个模块提交自己的 unit/integration/smoke 测试，完成前运行完整累计 smoke 套件；
- 当前无生产源码，CodeGraph 按既定决策在 Module 00 生成源码骨架后初始化。
