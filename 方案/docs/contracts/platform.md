# 平台公共契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 00 — project-setup
Consumers: all modules, web, server, tests
```

## 1. 通用标量

| 名称 | 类型 | 约束与单位 |
|---|---|---|
| `EntityId` | `string` | 必填，1–64 个 ASCII 字符，匹配 `^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$` |
| `UtcTimestamp` | `string` | RFC 3339 UTC，例如 `2026-07-14T08:00:00Z` |
| `RelativeMinute` | `integer` | 相对场景起点的整数分钟，`>=0` |
| `DurationMinute` | `integer` | 时长分钟，`>=0` |
| `TeuCount` | `integer` | TEU，`>=0` |
| `MoneyCents` | `integer` | 模拟金额分，`>=0` |
| `Sha256Hex` | `string` | 64 位小写十六进制 |
| `RatioCount` | `object` | `{numerator: integer>=0, denominator: integer>=0}`；分母为0表示 N/A |

传输层不保存浮点百分比。所有枚举拒绝未知值，Pydantic 使用 `extra="forbid"`。

## 2. ApiError

| 字段 | 类型 | 必填 | 说明 |
|---|---|:---:|---|
| `error.code` | `string` | 是 | 稳定机器错误码 |
| `error.message` | `string` | 是 | 可展示的简短中文说明，不含堆栈或密钥 |
| `error.details` | `object<string, unknown> \| null` | 是 | 字段错误或领域上下文，无详情为 `null` |
| `error.trace_id` | `string \| null` | 是 | 系统错误追踪号；校验错误可为 `null` |

示例：

```json
{"error":{"code":"VALIDATION_ERROR","message":"请求参数不合法","details":{"field":"overrides.closure_minutes"},"trace_id":null}}
```

## 3. 错误码

| code | HTTP | 可重试 | 适用语义 |
|---|---:|:---:|---|
| `VALIDATION_ERROR` | 422 | 否 | schema、范围或闭集字段失败 |
| `NOT_FOUND` | 404 | 否 | 场景、运行、评测不存在 |
| `RUN_ALREADY_ACTIVE` | 409 | 是 | 已有活动运行 |
| `STALE_CANDIDATE_SET` | 409 | 是 | 响应引用过期候选集 |
| `UNKNOWN_OPTION_ID` | 422 | 否 | 选项不属于当前可选集合 |
| `MODEL_UNAVAILABLE` | 503 | 是 | 模型超时、429 或服务不可用并耗尽重试 |
| `RUN_NOT_RESUMABLE` | 409 | 否 | 非 paused 运行调用恢复 |
| `INTEGRITY_CHECK_FAILED` | 500 | 否 | 确定性重放哈希不一致 |
| `INTERNAL_ERROR` | 500 | 视情况 | 未分类系统异常，必须返回 trace_id |

## 4. GET /api/v1/health

### HealthResponse

| 字段 | 类型 | 必填 | 说明 |
|---|---|:---:|---|
| `status` | `literal["ok"]` | 是 | 服务可响应 |
| `api_version` | `string` | 是 | API 契约版本，例如 `v1` |
| `engine_version` | `string \| null` | 是 | 引擎尚未加载时为 `null` |

响应：`200 application/json`。

```json
{"status":"ok","api_version":"v1","engine_version":null}
```

该端点无业务数据库写入，不暴露模型密钥、数据库路径或提示词。

## 5. 契约测试

Module 00 负责断言 200 响应逐字段匹配 `HealthResponse`，以及所有 API 错误都符合 `ApiError`。消费者不得通过错误文本子串判断业务分支，只能使用 `error.code`。

## 6. 结构化模型客户端

Module 00 只提供通用 OpenAI-compatible 传输接口，不拥有角色提示词或业务 schema：

| 字段 | 类型 | 说明 |
|---|---|---|
| `purpose` | `string` | `event_parse`、`proposal_port` 等稳定用途 |
| `prompt_version` | `string` | 提示词版本 |
| `input_payload` | `object<string, unknown>` | 已裁剪且不含密钥 |
| `output_schema_name` | `string` | 已发布 Pydantic schema 名 |
| `max_output_tokens` | `integer` | `1..4000` |

响应包含 `json_payload`、`configured_model`、`actual_model_version`、`input_tokens`、`output_tokens`、`elapsed_ms`。Module 04/07 拥有角色提示词与业务校验；Module 08 通过包装器增加超时、重试和时限预算，不修改客户端基础接口。
