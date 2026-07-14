# 00-project-setup — 工程骨架

## 1. 模块目标

建立可启动、可测试、可扩展注册的前后端骨架，为后续业务模块提供统一目录、依赖锁、错误契约和质量基座。

## 2. 负责功能

- Python 3.11/FastAPI 与 React/TypeScript/Vite 工程初始化；
- npm `package-lock.json` 与 uv `uv.lock` 依赖锁；
- `GET /api/v1/health`、统一 `ApiError`、环境变量加载和通用 OpenAI-compatible 结构化模型客户端；
- 后端 router 和前端 route descriptor 的稳定模块注册器；
- pytest、Vitest、Playwright 基座；骨架完成后执行 `codegraph init -i`。

## 3. 明确不负责

不实现场景、数据库业务表、调度、智能体、运行流程、SSE、评测或比赛 UI；不运行 Module 01 以后内容。

## 4. 用户旅程

开发者使用本机 Node 24.14.0 与 Python 3.11.9 安装锁定依赖 → 开发期分别启动 FastAPI 与 Vite → 浏览四个固定 URL 的空路由壳 → 调用 health 获得版本响应 → 运行后端与浏览器两条冒烟命令。生产配置可显式开启由 FastAPI 托管 `web/dist`。

## 5. 前端页面/组件

拥有应用壳、导航、错误边界和四个固定公共挂载点：`/scenarios`（场景控制台）、`/overview`（港区态势）、`/negotiation`（智能体协商）、`/reports`（决策报告）。未被后续模块挂载时显示空路由壳；不展示任何硬编码业务数字。

## 6. 后端 API

仅 `GET /api/v1/health`，响应和错误以 `方案/docs/contracts/前后端对接文档.md#module-00-platform` 为准。

## 7. 服务/业务逻辑

配置加载、结构化日志初始化、异常到 `ApiError` 的映射、通用模型传输客户端、约定式 router/route descriptor 自动发现，以及生产期开关控制的 `web/dist` 静态托管；无角色提示词或业务规则。开发期前后端分别启动。`LLM_API_KEY` 在首次真实模型调用时才校验，不能阻塞应用启动或 health。

## 8. 本模块拥有的数据表/数据结构

拥有 `ApiError`、`HealthResponse` 和通用模型请求/响应实现；无业务数据库表。

## 9. 本模块拥有的文件和目录

`server/pyproject.toml`、`server/uv.lock`、`server/app/__init__.py`、`server/app/main.py`、`server/app/core/`、`server/app/modules/__init__.py`、`web/index.html`、`web/package.json`、`web/package-lock.json`、`web/playwright.config.ts`、`web/vite.config.ts`、`web/tsconfig*.json`、`web/src/main.tsx`、`web/src/app/`、`web/tests/smoke/project_setup/`、`.env.example`、`.gitignore`、`.codegraph/`、`README.md`、`tests/unit/project_setup/`、`tests/integration/project_setup/`、`tests/smoke/project_setup/`。

后续模块拥有各自的 `server/app/modules/<module_key>/` 与 `web/src/features/<module_key>/`；Module 00 只拥有上述包入口、注册器和应用壳，不取得后续模块目录所有权。

## 10. 公共契约

拥有《前后端对接文档》第2节平台契约，包括 `ApiError`、`HealthResponse`、通用模型客户端、`RouterDescriptor`、`RouteDescriptor`、四个固定前端挂载点及静态托管边界。后续模块通过约定路径增加自己的 descriptor，不直接修改本模块入口文件。

## 11. 依赖的前序模块

无。开始前只依赖已批准的全局文档、Git 与 OpenSpec CLI。

## 12. 依赖本模块的后续模块

Module 01–10 全部依赖工程、错误和注册基座。

## 13. 错误和边界情况

缺失启动必需环境变量时启动失败并指出变量名；`LLM_API_KEY` 不属于启动必需项，只在首次真实模型调用时校验。任何错误均不得打印密钥。重复 router/module ID、重复 HTTP method/path、重复前端 route ID、重复 mount/path、挂载 ID 与路径不匹配、模块导入失败或无效日志配置，必须在启动或前端构建期明确失败，不允许后加载者覆盖。

## 14. 测试方法

pytest 断言 health 精确 schema、`ApiError` 信封结构和未处理异常映射的 `500 INTERNAL_ERROR`（含非空 `trace_id`）；Module 00 不测试 404/409/422 的业务触发语义。注册器测试覆盖稳定加载顺序及重复 ID/path 失败。Vitest 断言 App、四个 fallback 路由壳和 descriptor 冲突；Playwright 断言四个稳定 URL 的导航。

累计 smoke 从两条命令起步：后端 `uv run --project server pytest tests/smoke -q`；浏览器 `npm --prefix web run test:e2e`。后续模块完成前两条均须运行。

## 15. 验收标准

- FastAPI/Vite 可分别单命令启动；health 返回200且匹配契约；
- npm/uv 锁文件存在；pytest/Vitest/Playwright 基座可运行；
- 本机 Node 24.14.0 与 Python 3.11.9 是安装和生成锁文件的实际运行时；
- 后续测试模块可通过约定式 descriptor 注册，加载顺序与重复冲突行为匹配平台契约；
- 四个稳定 URL 均可导航，未挂载时显示 fallback；生产开关开启且 `web/dist` 存在时由 FastAPI 托管，开发期不要求构建产物；
- 后端与浏览器两条累计 smoke 命令通过；CodeGraph 索引健康；
- 未生成任何业务假数据或生产逻辑。

## 16. 实施阶段摘要

OpenSpec change：`module-00-project-setup`。已完成依赖与目录 → health/错误/模型传输/后端注册器/静态托管 → 前端壳/前端注册器 → 测试与 CodeGraph。任务组提交：`704c299`、`85e3b14`、`7e20b05`。

## 17. 当前状态

模块00完成，下一步模块01。OpenSpec change `module-00-project-setup` 的21项任务全部完成并归档到 `openspec/changes/archive/2026-07-14-module-00-project-setup/`，三份 capability spec 已同步到 `openspec/specs/`。后端 unit/integration 16项、Vitest 8项、后端 smoke 1项、Playwright 4项均通过；CodeGraph 索引 up to date。边界 diff 未发现章程第9节之外的实现文件。模块01必须使用新对话。

## 18. 开放问题/后续事项

无未裁决业务问题。环境运行时继续遵循 D-028；中文路径下的 uv 安装方式遵循 D-029。模块00不再进入业务开发；下一步仅在新对话启动模块01。
