# 00-project-setup — 工程骨架

## 1. 模块目标

建立可启动的前后端工程骨架与测试基座,为全部后续模块提供统一目录、依赖与质量工具。

## 2. 负责内容

- 仓库目录:`web/`(Vite + React + TS + AntD + ECharts + Vitest + Playwright)、`server/`(Python 3.12 + FastAPI + LangGraph + Pydantic v2 + SQLAlchemy + pytest)、`server/data/scenarios/`;
- 后端:`GET /api/v1/health` 返回 200;`.env.example`(LLM_BASE_URL / LLM_API_KEY / LLM_MODEL,真实密钥不入库);
- 前端:dev 页面可渲染,预留 态势/场景/协商/报告 四个路由壳;
- 测试基座:pytest 与 vitest 各一条冒烟用例跑通;
- 骨架完成后执行 `codegraph init -i`。

## 3. 明确不负责

任何业务逻辑、场景数据、数据库表、智能体代码、CI 流水线(本项目不设远程 CI,测试本地跑)。

## 4. 依赖

无(首个模块)。

## 5. 被依赖

全部后续模块。

## 6. 测试方法

`pytest` 冒烟(health 接口);`vitest` 冒烟(App 渲染);手动:一条命令分别启动前后端。

## 7. 验收标准

- [ ] `uvicorn` 启动后 `GET /api/v1/health` 返回 200;
- [ ] `npm run dev` 页面可访问,四个路由壳可切换;
- [ ] pytest / vitest 各至少 1 条用例通过;
- [ ] `codegraph init -i` 完成,索引健康;
- [ ] progress.md 已更新。

## 8. 当前状态 / 待办

未开始。Open Questions:无。
