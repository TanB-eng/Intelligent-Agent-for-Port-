import { describe, expect, it } from 'vitest'

import { decodeReliabilityFields } from './types'


describe('reliability contract decoder', () => {
  it('accepts the closed reliability read fields', () => {
    expect(decodeReliabilityFields({
      reliability_stage: 'round_1_complete', last_completed_event_seq: 4,
      elapsed_run_ms: 1200, elapsed_model_ms: 800, model_call_count: 2,
      extra_transport_retry_count: 1, soft_budget_triggered: false,
      hard_budget_triggered: false, degradation_reason: null,
      replay_available: true, graph_version: 'reliability-1', model_calls: [],
    }).last_completed_event_seq).toBe(4)
  })

  it('rejects invalid bounds and undeclared reliability fields', () => {
    expect(() => decodeReliabilityFields({
      reliability_stage: null, last_completed_event_seq: -1,
      elapsed_run_ms: 0, elapsed_model_ms: 0, model_call_count: 0,
      extra_transport_retry_count: 0, soft_budget_triggered: false,
      hard_budget_triggered: false, degradation_reason: null,
      replay_available: false, graph_version: null, model_calls: [],
    })).toThrow(/last_completed_event_seq/)
    expect(() => decodeReliabilityFields({
      reliability_stage: null, last_completed_event_seq: 0,
      elapsed_run_ms: 0, elapsed_model_ms: 0, model_call_count: 0,
      extra_transport_retry_count: 0, soft_budget_triggered: false,
      hard_budget_triggered: false, degradation_reason: null,
      replay_available: false, graph_version: null, model_calls: [], secret: true,
    })).toThrow(/undeclared/)
  })
})
