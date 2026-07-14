# 公共契约索引与治理规则

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 00 — project-setup
Consumers: Module 00–10, web, server, tests
```

## 1. 权威边界

本目录是前后端及跨模块公共字段的唯一权威来源。`architecture.md` 只记录关系和所有者，模块章程只链接契约，不复制字段定义。实现后 FastAPI OpenAPI、Pydantic 模型、TypeScript 类型和契约测试必须与本目录一致。

## 2. 契约文件

| 文件 | 内容 | 所有者 |
|---|---|---|
| `platform.md` | 通用标量、健康检查、错误信封 | Module 00 |
| `scenario.md` | 场景、覆盖参数、冻结快照 | Module 01 |
| `engine.md` | 策略、计划、仿真、指标、哈希 | Module 02 |
| `run-api.md` | 场景查询、运行创建与查询、运行事件 | Module 03 |
| `coordination.md` | 提案、冲突、候选、协商、选择、让步 | Module 04/05/06，逐类型标注 |
| `event-parse.md` | 自然语言事件解析预览 | Module 07 |
| `reliability.md` | SSE、暂停恢复、时延降级 | Module 08 |
| `evaluation.md` | 评测记录、报告查询、CLI 费用闸门 | Module 09 |

## 3. 每份契约必须具备

- `Status`、`Version`、`Owner`、`Consumers`；
- 字段名、类型、必填性、范围/单位、空值语义；
- 请求和响应示例；
- HTTP 状态码和 `ApiError` 错误码；
- 排序、幂等、版本兼容和确定性不变量；
- 所有者负责的契约测试及消费者集成测试。

## 4. 版本兼容

- 新增可选字段：递增次版本，例如 `1.0 → 1.1`；
- 删除字段、改名、修改类型或语义：递增主版本并先做影响分析；
- 契约变更必须先改本目录，再改所有者模块和消费者；
- 未在本目录发布的内部类型不得被其他模块引用。

## 5. 访问规则

- 跨模块写入必须调用所有者 service/repository；
- 跨模块读取使用发布的只读接口，不直接查询其他模块表；
- 前端只消费 HTTP/SSE 契约，不引用后端内部模型；
- 模型输出必须先通过契约对应的 Pydantic 闭集校验。
