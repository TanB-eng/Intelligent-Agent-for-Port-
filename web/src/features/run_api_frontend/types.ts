export type RunStatus = 'queued' | 'running' | 'paused' | 'completed' | 'failed'
export type RunStrategy = 'fcfs' | 'single_agent' | 'multi_agent'

export interface ApiErrorBody {
  code: string
  message: string
  details: Record<string, unknown> | null
  trace_id: string | null
}

export interface ScenarioOverrides {
  closure_minutes: number | null
  closed_berth_ids: string[]
  available_crane_count: number | null
}

export interface ScenarioSummary {
  scenario_id: string
  scenario_version: string
  name: string
  description: string
  preset_kind: 'basic' | 'competition' | 'pressure' | 'regression'
  synthetic_data: boolean
  default_closure_minutes: number
  berth_count: number
  crane_capacity: number
}

export interface IntegerOverrideRange { minimum: number; maximum: number; default: number }
export interface EntitySetOverrideRange { allowed_values: string[]; default: string[] }

export interface Berth {
  berth_id: string
  name: string
  compatible_vessel_ids: string[]
  availability: Array<{ start_minute: number; end_minute: number; capacity: number }>
}

export interface Vessel {
  vessel_id: string
  name: string
  eta_minute: number
  workload_teu: number
  max_crane_count: number
  original_berth_id: string
  original_start_minute: number
  original_end_minute: number
  original_crane_count: number
  desired_recovery_window: { start_minute: number; end_minute: number }
  desired_crane_count: number
}

export interface CargoBatch {
  cargo_batch_id: string
  vessel_id: string
  teu: number
  criticality: 'emergency' | 'cold_chain' | 'normal'
  connection_deadline_minute: number | null
  original_sequence: number
}

export interface ScenarioSnapshot {
  scenario_id: string
  scenario_version: string
  snapshot_schema_version: string
  scenario_start_at: string
  planning_horizon_minutes: number
  overrides: ScenarioOverrides
  berths: Berth[]
  crane_capacity_calendar: Array<{ start_minute: number; end_minute: number; capacity: number }>
  vessels: Vessel[]
  cargo_batches: CargoBatch[]
  crane_rate_teu_per_hour: number
  cost_parameters: { delay_cost_cents_per_minute: number; miss_penalty_cents_per_teu: number; berth_change_cost_cents: number }
  snapshot_hash: string
}

export interface ScenarioTemplate extends Omit<ScenarioSnapshot, 'snapshot_hash'> {
  allowed_override_ranges: {
    closure_minutes: IntegerOverrideRange
    closed_berth_ids: EntitySetOverrideRange
    available_crane_count: IntegerOverrideRange
  }
}

export interface CreateRunRequest {
  scenario_id: string
  overrides: ScenarioOverrides
  strategy: RunStrategy
  reference_preference_set_id: string | null
}

export interface CreateRunResponse {
  run_id: string
  status: 'queued'
  stage: 'freeze_snapshot'
  snapshot_hash: string
  created_at: string
}

export interface EfficiencyMetrics {
  urgent_ontime_teu: number
  urgent_total_teu: number
  urgent_missed_teu: number
  total_vessel_delay_minutes: number
  max_vessel_delay_minutes: number
  recovery_minutes: number
  simulated_loss_cents: number
  changed_berth_count: number
}

export interface RecoveryPlan {
  assignments: Array<{ vessel_id: string; berth_id: string; start_minute: number; end_minute: number; crane_count: number }>
  cargo_completions: Array<{ cargo_batch_id: string; vessel_id: string; sequence: number; completion_minute: number; met_connection_deadline: boolean | null }>
  snapshot_hash: string
  policy_hash: string
  engine_version: string
  plan_hash: string
}

export interface SimulationResult {
  feasible: boolean
  plan: RecoveryPlan | null
  infeasible_reasons: Array<{ code: string; entity_type: string; entity_id: string }>
  efficiency_metrics: EfficiencyMetrics | null
  metrics_version: string
  metrics_hash: string | null
}

export interface RunSummary {
  run_id: string
  scenario_id: string
  strategy: RunStrategy
  status: RunStatus
  stage: string
  feasible: boolean | null
  selection_mode: string | null
  degraded: boolean
  created_at: string
  updated_at: string
}

export interface RunDetail extends RunSummary {
  snapshot: ScenarioSnapshot
  selected_option: Record<string, unknown> | null
  result: SimulationResult | null
  last_event_seq: number
  pause_reason: string | null
  failure: ApiErrorBody | null
  replay_mode: boolean
}
