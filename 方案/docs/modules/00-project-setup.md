# 00-project-setup — 工程骨架

## 1. 模块目标

建立可启动、可测试、可扩展注册的前后端骨架，为后续业务模块提供统一目录、依赖锁、错误契约和质量基座。

## 2. 负责功能

- Python 3.12/FastAPI 与 React/TypeScript/Vite 工程初始化；
- npm `package-lock.json` 与 uv `uv.lock` 依赖锁；
- `GET /api/v1/health`、统一 `ApiError`、环境变量加载和通用 OpenAI-compatible 结构化模型客户端；
- 后端 router 和前端 route descriptor 的稳定模块注册器；
- pytest、Vitest、Playwright 基座；骨架完成后执行 `codegraph init -i`。

## 3. 明确不负责

不实现场景、数据库业务表、调度、智能体、运行流程、SSE、评测或比赛 UI；不运行 Module 01 以后内容。

## 4. 用户旅程

开发者安装依赖 → 启动 FastAPI 与 Vite → 浏览四个空路由壳 → 调用 health 获得版本响应 → 运行前后端冒烟测试。

## 5. 前端页面/组件

拥有应用壳、导航、错误边界和场景/态势/协商/报告四个空路由壳；不展示任何硬编码业务数字。

## 6. 后端 API

仅 `GET /api/v1/health`，响应和错误以 `方案/docs/contracts/前后端对接文档.md#module-00-platform` 为准。

## 7. 服务/业务逻辑

配置加载、结构化日志初始化、异常到 `ApiError` 的映射、通用模型传输客户端、模块 router 自动发现；无角色提示词或业务规则。

## 8. 本模块拥有的数据表/数据结构

拥有 `ApiError`、`HealthResponse` 和通用模型请求/响应实现；无业务数据库表。

## 9. 本模块拥有的文件和目录

`server/pyproject.toml`、`server/uv.lock`、`server/app/main.py`、`server/app/core/`、`web/package.json`、`web/package-lock.json`、`web/vite.config.ts`、`web/tsconfig*.json`、`web/src/main.tsx`、`web/src/app/`、`.env.example`、`.gitignore`、`README.md`、`tests/unit/project_setup/`、`tests/smoke/project_setup/`。

## 10. 公共契约

拥有《前后端对接文档》第2节平台契约。后续模块通过注册器增加自己的 router/route descriptor，不直接修改本模块入口文件。

## 11. 依赖的前序模块

无。开始前只依赖已批准的全局文档、Git 与 OpenSpec CLI。

## 12. 依赖本模块的后续模块

Module 01–10 全部依赖工程、错误和注册基座。

## 13. 错误和边界情况

缺失必需环境变量时启动失败并指出变量名；不得打印密钥。重复 router ID、路由冲突、无效日志配置必须在启动期失败。

## 14. 测试方法

pytest 断言 health 精确 schema；Vitest 断言 App 和路由壳渲染；Playwright 断言导航；运行 `pytest tests/smoke -q` 作为累计套件起点。

## 15. 验收标准

- FastAPI/Vite 可分别单命令启动；health 返回200且匹配契约；
- npm/uv 锁文件存在；pytest/Vitest/Playwright 基座可运行；
- 后续测试模块可通过描述文件注册；CodeGraph 索引健康；
- 未生成任何业务假数据或生产逻辑。

## 16. 实施阶段摘要

OpenSpec change：`module-00-project-setup`。阶段：依赖与目录 → health/错误 → 前端壳/注册器 → 测试与 CodeGraph。OpenSpec tasks 是实施细节权威。

## 17. 当前状态

未开始；等待全局文档门通过后创建 OpenSpec change，生成 tasks 后等待用户批准代码实施。

## 18. 开放问题/后续事项

无未裁决业务问题。Module 00 OpenSpec 设计需最终确认 Node/npm 与 uv 的可用版本，但不得更换已定技术栈。
