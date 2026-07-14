# 03-run-api-frontend — 最小纵向切片

## 1. 模块目标

打通“选择场景→创建 FCFS 运行→查询结果→查看港区态势、甘特图与指标”的首个可运行纵向切片。

## 2. 负责功能

场景/运行 HTTP API、`runs`/`run_events` 持久化、单活动运行锁、轮询刷新、场景控制台、港区态势总览、FCFS 甘特图和指标卡。

## 3. 明确不负责

不实现模型、提案/候选/共识、自然语言解析、SSE/checkpoint 或评测；Module 08 之前保留轮询。

## 4. 用户旅程

操作者选择预设 → 编辑结构化覆盖 → 启动 FCFS → 页面轮询状态 → 查看泊位/船舶/货物态势、恢复甘特图和引擎指标。

## 5. 前端页面/组件

拥有场景控制台、港区态势总览、运行状态容器、FCFS 甘特图和基础指标卡；通过 Module 00 route descriptor 注册。

## 6. 后端 API

拥有 `GET /api/v1/scenarios`、`GET /api/v1/scenarios/{id}`、`POST /api/v1/runs`、`GET /api/v1/runs`、`GET /api/v1/runs/{id}`。

## 7. 服务/业务逻辑

`RunService`、`RunEventWriter`、单活动运行守卫、FCFS 执行适配器、运行查询 read model。其他模块写运行事件必须调用公开服务。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `runs`、`run_events` 和最终结果记录。`runs.snapshot_json` 是 Module 01 快照不可变副本；不拥有场景定义表。

## 9. 本模块拥有的文件和目录

`server/app/modules/run_api_frontend/`、`web/src/features/run_api_frontend/`、`tests/unit/run_api_frontend/`、`tests/integration/run_api_frontend/`、`tests/smoke/run_api_frontend/`。

## 10. 公共契约

实现 `run-api.md`，消费 `platform.md`、`scenario.md`、`engine.md`。公开 `RunService`/`RunEventWriter` 给04/05/06/08。

## 11. 依赖的前序模块

直接依赖 Module 00 平台契约、Module 01 场景服务和 Module 02 引擎。

## 12. 依赖本模块的后续模块

Module 04、05、06、07、08、10 直接消费运行 API、事件服务或 UI read model。

## 13. 错误和边界情况

未知场景404、非法覆盖422、重复启动409、后台异常 failed、刷新恢复、无紧急货 N/A、feasible=false 无甘特计划。

## 14. 测试方法

API 202/404/409/422；RunEvent seq；数据库写入；Vitest 组件；Playwright 从主场景到 FCFS 结果；指标与 Module 02 黄金值一致；累计 smoke 全跑。

## 15. 验收标准

- 完整纵向链路可用；态势与全部数字来自 API；
- app.db 只含本模块拥有的运行表；
- 页面刷新能通过 GET 恢复；
- 后续模块可经服务写事件而无需直接访问表。

## 16. 实施阶段摘要

OpenSpec change：`module-03-run-api-frontend`。阶段：表/服务 → API → 轮询页面 → 态势/甘特图 → E2E/smoke。

## 17. 当前状态

未开始；依赖 Module 02 已验证归档。

## 18. 开放问题/后续事项

SSE、恢复按钮和历史回放明确留给 Module 08；本模块不得提前实现。
