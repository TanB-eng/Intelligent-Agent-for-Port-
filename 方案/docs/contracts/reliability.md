# SSE、暂停恢复与时延降级契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 08 — reliability
Consumers: web, Module 03, 05, 06, 09, tests
```

## 1. GET /api/v1/runs/{run_id}/events

响应类型 `text/event-stream`。每个业务事件：

```text
id: <RunEvent.seq>
event: run_event
data: <RunEvent JSON 单行>
```

客户端可发送 `Last-Event-ID: <integer>`；服务端先按 seq 升序补发 `seq > Last-Event-ID` 的持久化事件，再订阅新事件。断线不改变运行状态，也不取消后台任务。

心跳每15秒发送：

```text
event: heartbeat
data: {"run_id":"...","last_event_seq":12}
```

未知运行 `404 NOT_FOUND`；Last-Event-ID 非整数或小于0返回 `422 VALIDATION_ERROR`；已清理且无法补发返回 `410` 与 `NOT_FOUND`。MVP 不清理正式演示事件。

## 2. POST /api/v1/runs/{run_id}/resume

### ResumeRunResponse

| 字段 | 类型 | 说明 |
|---|---|---|
| `run_id` | `EntityId` | 运行ID |
| `status` | `literal["queued"]` | 已排队恢复 |
| `resume_from_stage` | `string` | checkpoint 节点 |
| `last_completed_event_seq` | `integer` | 已完成事件上界 |

仅 `paused` 可恢复，成功 `202`；其他状态 `409 RUN_NOT_RESUMABLE`；不存在 `404`。恢复不得重算已完成节点。

## 3. 暂停、失败和业务不可行

| 情况 | 结果 |
|---|---|
| 模型超时/429/服务不可用耗尽重试 | `paused` |
| 进程重启发现未完成运行 | `paused` |
| 哈希不一致/数据库损坏/引擎不变量破坏 | `failed` |
| 没有可行调度 | `completed + feasible=false` |
| SSE 断开 | 状态不变 |

## 4. 时延预算字段

RunDetail 增加：

| 字段 | 类型 | 说明 |
|---|---|---|
| `elapsed_model_ms` | `integer` | 模型阶段累计耗时 |
| `soft_budget_triggered` | `boolean` | 55秒后不进入第二轮 |
| `hard_budget_triggered` | `boolean` | 85秒进入 paused |
| `degradation_reason` | `time_budget \| model_unavailable \| null` | 降级原因 |
| `replay_available` | `boolean` | 是否有明确标注历史回放 |

时间预算兜底必须显示 `selection_mode=deterministic_fallback`，不得冒充共识。

## 5. checkpoint 所有权与测试

Module 08 唯一拥有 `checkpoints.db` 的接入与生命周期；业务运行状态仍通过 Module 03 `RunService` 写入。测试覆盖断线补发不丢不重、进程重启、paused 恢复、55/85秒、并发写锁和至少3次真实模型运行的中位时延。
