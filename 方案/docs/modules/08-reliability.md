# 08-reliability — SSE、checkpoint 与时延预算

## 1. 模块目标

在不改变业务节点语义的前提下，为完整两轮图增加实时事件、断线续传、暂停恢复、时限降级、真实模型适配和历史回放。

## 2. 负责功能

SSE/Last-Event-ID、checkpoint、进程重启暂停、resume、单写队列/WAL、55/85秒预算、DeepSeek 传输重试、延迟/tokens 审计和回放模式。

## 3. 明确不负责

不重新实现提案/候选/共识/让步，不直接写业务表，不执行正式三臂评测，不制作比赛材料。

## 4. 用户旅程

操作者启动多智能体运行 → SSE 实时看到事件 → 刷新/断网后从最后 seq 恢复 → 模型故障时看到 paused 并恢复，或进入明确标注回放。

## 5. 前端页面/组件

拥有 SSE 数据源、连接状态、恢复按钮、软/硬预算标签和历史回放标识；业务时间线组件仍归05/06。

## 6. 后端 API

拥有 `GET /api/v1/runs/{id}/events` 和 `POST /api/v1/runs/{id}/resume`。

## 7. 服务/业务逻辑

`ReliabilityRunner` 包装 Module 06 完整图；SSE broker、checkpoint adapter、单写队列、时限控制、模型 client/retry 和 replay loader。

## 8. 本模块拥有的数据表/数据结构

唯一拥有 `checkpoints.db` 接入与 lifecycle；不拥有 app.db 表。运行状态/事件通过 Module 03 RunService/RunEventWriter 写入。

## 9. 本模块拥有的文件和目录

`server/app/modules/reliability/`、`web/src/features/reliability/`、`tests/unit/reliability/`、`tests/integration/reliability/`、`tests/smoke/reliability/`。

## 10. 公共契约

拥有 `方案/docs/contracts/前后端对接文档.md#module-08-reliability`，消费第5节运行契约、Module 05 选择服务和 Module 06 完整两轮图。

## 11. 依赖的前序模块

直接依赖 Module 00 模型传输接口、Module 03、05、06；不能只声明依赖05。

## 12. 依赖本模块的后续模块

Module 09 使用可靠运行器执行真实评测，Module 10 使用 SSE/恢复/回放演示路径。

## 13. 错误和边界情况

断线重连、重复 Last-Event-ID、进程杀死、checkpoint 缺失、429/超时、55/85秒、数据库写锁、回放来源缺失和非 paused 恢复均有明确结果。

## 14. 测试方法

故障注入、SSE 不丢不重、子进程重启、并发写、预算虚拟时钟、回放标签；真实模型1次只验证连通，至少3次完整运行才计算中位时延；累计 smoke 全跑。

## 15. 验收标准

- 刷新/SSE断线/进程重启不丢已完成节点；
- 55秒跳过第二轮并标注兜底，85秒 paused+回放入口；
- 3次真实主场景运行均记录阶段延迟、tokens、模型版本，才报告中位数；
- 云 API 不可用时不伪造实时协商。

## 16. 实施阶段摘要

OpenSpec change：`module-08-reliability`。阶段：单写队列/checkpoint → SSE → resume → 时限/模型重试 → 回放/故障测试。

## 17. 当前状态

未开始；依赖 Module 06 已验证归档，按串行顺序在 Module 07 后实施。

## 18. 开放问题/后续事项

若3次实测中位时延仍超过60秒，必须记录新决定调整提示词/阶段预算；不得擅自删除核心一轮协商。
