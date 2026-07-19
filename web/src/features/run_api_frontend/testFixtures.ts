import type { RunDetail } from './types'


export function runDetail(overrides: Partial<RunDetail> = {}): RunDetail {
  return {
    run_id: 'run-1', scenario_id: 'competition-main', strategy: 'fcfs', status: 'completed', stage: 'finalize_run', feasible: true,
    selection_mode: 'fcfs', degraded: false, created_at: '2026-07-19T00:00:00Z', updated_at: '2026-07-19T00:00:01Z',
    snapshot: {
      scenario_id: 'competition-main', scenario_version: '1.0.0', snapshot_schema_version: '1.2', scenario_start_at: '2026-07-14T00:00:00Z', planning_horizon_minutes: 4320,
      overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
      berths: [
        { berth_id: 'berth-c2', name: '二号泊位', compatible_vessel_ids: [], availability: [] },
        { berth_id: 'berth-c1', name: '一号泊位', compatible_vessel_ids: [], availability: [] },
      ],
      crane_capacity_calendar: [],
      vessels: [
        { vessel_id: 'vessel-c2', name: '远洋轮', eta_minute: 500, workload_teu: 8, max_crane_count: 1, original_berth_id: 'berth-c2', original_start_minute: 180, original_end_minute: 240, original_crane_count: 1, desired_recovery_window: { start_minute: 510, end_minute: 700 }, desired_crane_count: 1 },
        { vessel_id: 'vessel-c1', name: '海辰轮', eta_minute: 420, workload_teu: 10, max_crane_count: 2, original_berth_id: 'berth-c1', original_start_minute: 120, original_end_minute: 180, original_crane_count: 2, desired_recovery_window: { start_minute: 480, end_minute: 600 }, desired_crane_count: 2 },
      ],
      cargo_batches: [{ cargo_batch_id: 'cargo-1', vessel_id: 'vessel-c1', teu: 6, criticality: 'emergency', connection_deadline_minute: 540, original_sequence: 1 }],
      crane_rate_teu_per_hour: 20,
      cost_parameters: { delay_cost_cents_per_minute: 1, miss_penalty_cents_per_teu: 2, berth_change_cost_cents: 3 },
      snapshot_hash: 'a'.repeat(64),
    },
    selected_option: null,
    result: {
      feasible: true, infeasible_reasons: [], metrics_version: 'metrics-1', metrics_hash: 'b'.repeat(64),
      plan: {
        assignments: [
          { vessel_id: 'vessel-c2', berth_id: 'berth-c2', start_minute: 510, end_minute: 540, crane_count: 1 },
          { vessel_id: 'vessel-c1', berth_id: 'berth-c1', start_minute: 480, end_minute: 510, crane_count: 2 },
        ],
        cargo_completions: [{ cargo_batch_id: 'cargo-1', vessel_id: 'vessel-c1', sequence: 1, completion_minute: 505, met_connection_deadline: true }],
        snapshot_hash: 'a'.repeat(64), policy_hash: 'c'.repeat(64), engine_version: 'engine-1', plan_hash: 'd'.repeat(64),
      },
      efficiency_metrics: { urgent_ontime_teu: 3, urgent_total_teu: 6, urgent_missed_teu: 3, total_vessel_delay_minutes: 330, max_vessel_delay_minutes: 330, recovery_minutes: 30, simulated_loss_cents: 97200, changed_berth_count: 0 },
    },
    last_event_seq: 3, pause_reason: null, failure: null, replay_mode: false,
    ...overrides,
  }
}
