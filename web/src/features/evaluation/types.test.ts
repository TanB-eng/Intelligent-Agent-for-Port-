import { describe, expect, it } from 'vitest'

import { decodeEvaluationReport, type EvaluationReport } from './types'


export const reportFixture: EvaluationReport = {
  evaluation: {
    evaluation_id: 'evaluation-1', status: 'completed',
    scenario_ids: Array.from({ length: 10 }, (_, index) => `scenario-${index}`),
    fcfs_repeats: 1, single_agent_repeats: 3, multi_agent_repeats: 3,
    model_name: 'evaluation-fake', actual_model_versions: ['evaluation-fake-v1'],
    prompt_versions: { selection: 'selection-v1' }, engine_version: 'engine-1', metrics_version: 'metrics-1',
    evaluation_config_hash: 'a'.repeat(64), estimated_model_call_upper_bound: 990,
    estimated_cost_upper_bound_cents: 0, real_model_confirmed: false,
    started_at: '2026-07-21T00:00:00Z', completed_at: '2026-07-21T00:01:00Z',
  },
  metrics: [{
    metric_name: 'acceptance', strategy: 'multi_agent', sample_count: 3,
    median_numerator: 2, median_denominator: 3,
    q1_numerator: 1, q1_denominator: 2, q3_numerator: 3, q3_denominator: 4,
    paired_delta_median_numerator: 1, paired_delta_median_denominator: 6, unit: 'ratio',
  }],
  feasibility_rates: {
    fcfs: { numerator: 3, denominator: 3 },
    single_agent: { numerator: 3, denominator: 3 },
    multi_agent: { numerator: 3, denominator: 3 },
  },
  preference_set_hash_check_passed: true,
  coordination_hypothesis_met: true,
  efficiency_non_inferiority_met: true,
  allowed_claim: 'Registered server claim.',
  model_call_count: 0, elapsed_ms: 1000, estimated_cost_cents: 0,
  audit_artifact_path: 'evaluation/evaluation-1.json',
}

describe('evaluation report decoder', () => {
  it('accepts exact integer, rational, hash, model and cost audit fields', () => {
    expect(decodeEvaluationReport(reportFixture)).toEqual(reportFixture)
  })

  it('rejects unknown fields and non-integer counts', () => {
    expect(() => decodeEvaluationReport({ ...reportFixture, surprise: true })).toThrow(/undeclared/)
    expect(() => decodeEvaluationReport({ ...reportFixture, model_call_count: 0.5 })).toThrow(/model_call_count/)
  })

  it('rejects invalid rational and mixed completion semantics', () => {
    const invalidRatio = structuredClone(reportFixture)
    invalidRatio.feasibility_rates.fcfs.denominator = 0
    expect(() => decodeEvaluationReport(invalidRatio)).toThrow(/denominator/)
    const running = structuredClone(reportFixture)
    ;(running.evaluation as unknown as { status: string }).status = 'running'
    expect(() => decodeEvaluationReport(running)).toThrow(/completed/)
  })
})
