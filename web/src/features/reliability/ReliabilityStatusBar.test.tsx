import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ReliabilityStatusBar } from './ReliabilityStatusBar'


describe('ReliabilityStatusBar', () => {
  it('shows checkpoint, cursor, soft budget, and deterministic fallback wording', () => {
    render(<ReliabilityStatusBar fields={{
      reliability_stage: 'round_1_complete', last_completed_event_seq: 4,
      elapsed_run_ms: 55_100, elapsed_model_ms: 50_000, model_call_count: 3,
      extra_transport_retry_count: 1, soft_budget_triggered: true,
      hard_budget_triggered: false, degradation_reason: 'time_budget',
      replay_available: true, graph_version: 'reliability-1', model_calls: [],
    }} connection="live" />)
    expect(screen.getByText(/round_1_complete/)).toBeInTheDocument()
    expect(screen.getByText(/SEQ 4/)).toBeInTheDocument()
    expect(screen.getByText(/确定性兜底/)).toBeInTheDocument()
    expect(screen.queryByText(/共识/)).not.toBeInTheDocument()
  })

  it('marks historical replay and disables live semantics', () => {
    render(<ReliabilityStatusBar fields={{
      reliability_stage: null, last_completed_event_seq: 0,
      elapsed_run_ms: 0, elapsed_model_ms: 0, model_call_count: 0,
      extra_transport_retry_count: 0, soft_budget_triggered: false,
      hard_budget_triggered: false, degradation_reason: null,
      replay_available: false, graph_version: null, model_calls: [],
    }} connection="replay" sourceRunId="run-source" />)
    expect(screen.getByText(/历史回放/)).toBeInTheDocument()
    expect(screen.getByText(/run-source/)).toBeInTheDocument()
  })
})
