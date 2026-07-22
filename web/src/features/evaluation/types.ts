export type Strategy = 'fcfs' | 'single_agent' | 'multi_agent'
export type MetricUnit = 'teu' | 'minute' | 'cents' | 'count' | 'ratio'
export interface ExactRatio { numerator: number; denominator: number }
export interface EvaluationRun {
  evaluation_id: string; status: 'completed'; scenario_ids: string[]
  fcfs_repeats: 1; single_agent_repeats: 3; multi_agent_repeats: 3
  model_name: string; actual_model_versions: string[]; prompt_versions: Record<string, string>
  engine_version: string; metrics_version: string; evaluation_config_hash: string
  estimated_model_call_upper_bound: number; estimated_cost_upper_bound_cents: number
  real_model_confirmed: boolean; started_at: string; completed_at: string
}
export interface EvaluationMetricSummary {
  metric_name: string; strategy: Strategy; sample_count: number
  median_numerator: number; median_denominator: number
  q1_numerator: number; q1_denominator: number; q3_numerator: number; q3_denominator: number
  paired_delta_median_numerator: number | null; paired_delta_median_denominator: number | null
  unit: MetricUnit
}
export interface EvaluationReport {
  evaluation: EvaluationRun; metrics: EvaluationMetricSummary[]
  feasibility_rates: Record<Strategy, ExactRatio>
  preference_set_hash_check_passed: boolean
  coordination_hypothesis_met: boolean; efficiency_non_inferiority_met: boolean
  allowed_claim: string; model_call_count: number; elapsed_ms: number
  estimated_cost_cents: number; audit_artifact_path: string
}

const reportKeys = ['evaluation', 'metrics', 'feasibility_rates', 'preference_set_hash_check_passed', 'coordination_hypothesis_met', 'efficiency_non_inferiority_met', 'allowed_claim', 'model_call_count', 'elapsed_ms', 'estimated_cost_cents', 'audit_artifact_path']
const runKeys = ['evaluation_id', 'status', 'scenario_ids', 'fcfs_repeats', 'single_agent_repeats', 'multi_agent_repeats', 'model_name', 'actual_model_versions', 'prompt_versions', 'engine_version', 'metrics_version', 'evaluation_config_hash', 'estimated_model_call_upper_bound', 'estimated_cost_upper_bound_cents', 'real_model_confirmed', 'started_at', 'completed_at']
const metricKeys = ['metric_name', 'strategy', 'sample_count', 'median_numerator', 'median_denominator', 'q1_numerator', 'q1_denominator', 'q3_numerator', 'q3_denominator', 'paired_delta_median_numerator', 'paired_delta_median_denominator', 'unit']

export function decodeEvaluationReport(value: unknown): EvaluationReport {
  const report = record(value, 'report'); exactKeys(report, reportKeys, 'report')
  const evaluation = record(report.evaluation, 'evaluation'); exactKeys(evaluation, runKeys, 'evaluation')
  if (evaluation.status !== 'completed' || typeof evaluation.completed_at !== 'string') throw new Error('evaluation must be completed')
  if (!Array.isArray(evaluation.scenario_ids) || evaluation.scenario_ids.length !== 10 || new Set(evaluation.scenario_ids).size !== 10 || !evaluation.scenario_ids.every(isString)) throw new Error('scenario_ids is invalid')
  if (evaluation.fcfs_repeats !== 1 || evaluation.single_agent_repeats !== 3 || evaluation.multi_agent_repeats !== 3) throw new Error('repeat counts are invalid')
  for (const key of ['estimated_model_call_upper_bound', 'estimated_cost_upper_bound_cents'] as const) integer(evaluation[key], key)
  for (const key of ['evaluation_id', 'model_name', 'engine_version', 'metrics_version', 'started_at', 'completed_at'] as const) string(evaluation[key], key)
  hash(evaluation.evaluation_config_hash, 'evaluation_config_hash')
  if (typeof evaluation.real_model_confirmed !== 'boolean') throw new Error('real_model_confirmed is invalid')
  if (!Array.isArray(evaluation.actual_model_versions) || !evaluation.actual_model_versions.every(isString)) throw new Error('actual_model_versions is invalid')
  stringRecord(evaluation.prompt_versions, 'prompt_versions')
  if (!Array.isArray(report.metrics)) throw new Error('metrics is invalid')
  report.metrics.forEach((item) => decodeMetric(item))
  const rates = record(report.feasibility_rates, 'feasibility_rates'); exactKeys(rates, ['fcfs', 'single_agent', 'multi_agent'], 'feasibility_rates')
  for (const strategy of ['fcfs', 'single_agent', 'multi_agent']) ratio(rates[strategy], `${strategy} denominator`)
  for (const key of ['preference_set_hash_check_passed', 'coordination_hypothesis_met', 'efficiency_non_inferiority_met'] as const) if (typeof report[key] !== 'boolean') throw new Error(`${key} is invalid`)
  for (const key of ['model_call_count', 'elapsed_ms', 'estimated_cost_cents'] as const) integer(report[key], key)
  string(report.allowed_claim, 'allowed_claim'); string(report.audit_artifact_path, 'audit_artifact_path')
  return value as EvaluationReport
}

function decodeMetric(value: unknown) {
  const metric = record(value, 'metric'); exactKeys(metric, metricKeys, 'metric')
  string(metric.metric_name, 'metric_name'); integer(metric.sample_count, 'sample_count')
  if (!['fcfs', 'single_agent', 'multi_agent'].includes(String(metric.strategy))) throw new Error('strategy is invalid')
  if (!['teu', 'minute', 'cents', 'count', 'ratio'].includes(String(metric.unit))) throw new Error('unit is invalid')
  for (const prefix of ['median', 'q1', 'q3']) ratio({ numerator: metric[`${prefix}_numerator`], denominator: metric[`${prefix}_denominator`] }, `${prefix} denominator`)
  const pairedNull = metric.paired_delta_median_numerator === null && metric.paired_delta_median_denominator === null
  if (!pairedNull) ratio({ numerator: metric.paired_delta_median_numerator, denominator: metric.paired_delta_median_denominator }, 'paired denominator')
}
function ratio(value: unknown, label: string): ExactRatio { const item = record(value, label); integer(item.numerator, `${label} numerator`, true); integer(item.denominator, `${label} denominator`); if ((item.denominator as number) <= 0) throw new Error(`${label} denominator is invalid`); return item as unknown as ExactRatio }
function integer(value: unknown, label: string, signed = false) { if (!Number.isInteger(value) || (!signed && (value as number) < 0)) throw new Error(`${label} is invalid`) }
function string(value: unknown, label: string): asserts value is string { if (!isString(value) || !value) throw new Error(`${label} is invalid`) }
function hash(value: unknown, label: string) { if (!isString(value) || !/^[0-9a-f]{64}$/.test(value)) throw new Error(`${label} is invalid`) }
function record(value: unknown, label: string): Record<string, unknown> { if (typeof value !== 'object' || value === null || Array.isArray(value)) throw new Error(`${label} must be an object`); return value as Record<string, unknown> }
function exactKeys(value: Record<string, unknown>, keys: string[], label: string) { const undeclared = Object.keys(value).find((key) => !keys.includes(key)); if (undeclared) throw new Error(`undeclared ${label} field: ${undeclared}`); const missing = keys.find((key) => !(key in value)); if (missing) throw new Error(`missing ${label} field: ${missing}`) }
function stringRecord(value: unknown, label: string) { const item = record(value, label); if (!Object.values(item).every(isString)) throw new Error(`${label} is invalid`) }
function isString(value: unknown): value is string { return typeof value === 'string' }
