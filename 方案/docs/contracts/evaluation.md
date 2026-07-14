# 三臂评测与报告契约

```text
Status: Draft — Global Validation In Progress
Version: 1.0
Owner: Module 09 — evaluation
Consumers: web, Module 01–08 read models, Module 10, tests
```

## 1. EvaluationRun

| 字段 | 类型 | 说明 |
|---|---|---|
| `evaluation_id` | `EntityId` | 评测批次 |
| `status` | `queued \| running \| completed \| failed` | 批次状态 |
| `scenario_ids` | `EntityId[]` | 固定10场景 |
| `fcfs_repeats` | `literal[1]` | 每场景1次 |
| `single_agent_repeats` | `literal[3]` | 每场景3次 |
| `multi_agent_repeats` | `literal[3]` | 每场景3次 |
| `model_name` | `string` | 配置模型名 |
| `actual_model_versions` | `string[]` | 响应元数据去重 |
| `prompt_versions` | `object<string,string>` | 各角色版本 |
| `engine_version` | `string` | 引擎版本 |
| `started_at` | `UtcTimestamp` | 开始时间 |
| `completed_at` | `UtcTimestamp \| null` | 完成后填写 |

## 2. EvaluationMetricSummary

| 字段 | 类型 | 说明 |
|---|---|---|
| `metric_name` | `string` | 已注册指标 |
| `strategy` | `fcfs \| single_agent \| multi_agent` | 策略 |
| `sample_count` | `integer` | 实际有效样本数 |
| `median_numerator` | `integer` | 整数统计值或比例分子 |
| `median_denominator` | `integer` | 普通整数指标固定1；比例可>1 |
| `q1_numerator` | `integer` | IQR 下界 |
| `q1_denominator` | `integer` | 分母 |
| `q3_numerator` | `integer` | IQR 上界 |
| `q3_denominator` | `integer` | 分母 |
| `paired_delta_median` | `integer \| null` | 相对单智能体的场景内配对差值 |
| `unit` | `teu \| minute \| cents \| count \| ratio` | 单位 |

不执行显著性检验，不返回 p 值。`urgent_total_teu=0` 的比例样本为 N/A，不进入汇总。

## 3. GET /api/v1/evaluations/latest

### EvaluationReport

| 字段 | 类型 | 说明 |
|---|---|---|
| `evaluation` | `EvaluationRun` | 最新完成批次 |
| `metrics` | `EvaluationMetricSummary[]` | 稳定排序 |
| `feasibility_rates` | `object<strategy, RatioCount>` | 三臂可行率 |
| `preference_set_hash_check_passed` | `boolean` | 三臂同源性 |
| `coordination_hypothesis_met` | `boolean` | 接受率提升>=10个百分点 |
| `efficiency_non_inferiority_met` | `boolean` | 三项非劣边界均满足 |
| `allowed_claim` | `string` | 按预注册规则自动生成 |
| `model_call_count` | `integer` | 实际调用数 |
| `elapsed_ms` | `integer` | 总耗时 |
| `estimated_cost_cents` | `MoneyCents` | 模拟/账单估计并标注 |
| `audit_artifact_path` | `string` | 本地相对路径，不暴露系统绝对路径 |

成功 `200`；尚无完成评测 `404 NOT_FOUND`。

## 4. CLI 费用闸门

```text
python -m server.app.modules.evaluation.cli --config <path> --confirm-cost
```

未传 `--confirm-cost` 时只输出场景数、预计模型调用上限和预计费用，退出码2且不调用模型。并发上限2，绕过 HTTP 单任务锁但共用同一引擎和契约。

## 5. 同源不变量与测试

每个 `(scenario_id, repeat_index)` 只有一份 `ReferencePreferenceSet` 和 `preference_set_hash`；单智能体、多智能体读取同一份，FCFS 只接受事后统一评分。不同 engine_version、snapshot_hash 或 preference_set_hash 混入同一配对时评测失败。Module 09 负责评分黄金测试、费用闸门、无 p 值、三臂同源和报告 schema。
