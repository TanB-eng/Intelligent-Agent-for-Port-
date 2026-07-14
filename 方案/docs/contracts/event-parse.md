# 事件解析 API 契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 07 — event-parse
Consumers: web, Module 01, Module 03, tests
```

## 1. POST /api/v1/events/parse

### ParseEventRequest

| 字段 | 类型 | 必填 | 约束 |
|---|---|:---:|---|
| `scenario_id` | `EntityId` | 是 | 用于校验泊位和岸桥范围 |
| `event_text` | `string` | 是 | 去首尾空白后1–1000字 |

### ParsedEvent

| 字段 | 类型 | 必填 | 说明 |
|---|---|:---:|---|
| `event_type` | `literal["TYPHOON_CLOSURE"]` | 是 | MVP 唯一事件类型 |
| `suggested_overrides` | `ScenarioOverrides` | 是 | 模型建议，经闭集校验 |
| `warnings` | `string[]` | 是 | 缺失/模糊信息说明 |
| `source` | `literal["model_suggestion"]` | 是 | UI 必须展示该归因 |
| `model_version` | `string` | 是 | 实际响应元数据 |
| `prompt_version` | `string` | 是 | 审计版本 |

成功 `200`。不存在场景 `404 NOT_FOUND`；未知泊位、越界时长/岸桥、额外字段 `422 VALIDATION_ERROR`；模型重试耗尽 `503 MODEL_UNAVAILABLE`。

```json
{"scenario_id":"competition-main","event_text":"台风封港8小时，开放2个泊位和4台岸桥"}
```

```json
{"event_type":"TYPHOON_CLOSURE","suggested_overrides":{"closure_minutes":480,"closed_berth_ids":[],"available_crane_count":4},"warnings":[],"source":"model_suggestion","model_version":"deepseek-chat@response-metadata","prompt_version":"event-parse-v1"}
```

## 2. 确认语义

解析结果不创建运行、不写数据库、不包含 `confirmed` 字段。确认是前端本地状态；用户可修改建议值，最终由 `POST /api/v1/runs` 提交结构化 overrides。模型不可用时，结构化表单仍可直接启动运行。

## 3. 安全与测试

原始文本只进入事件解析智能体，业务智能体仅看冻结快照。提示注入不得产生闭集外字段。Module 07 负责正常、幻觉实体、越界、额外字段、超时和表单降级契约测试。
