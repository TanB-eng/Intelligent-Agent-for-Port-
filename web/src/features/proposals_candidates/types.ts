export type AgentRole = 'port' | 'carrier' | 'cargo_owner'

export interface ProposalAction {
  action_id: string
  action_type: 'set_vessel_priority' | 'set_berth_preference' | 'request_crane_count' | 'request_start_window' | 'accept_delay' | 'protect_cargo_batch' | 'set_cargo_order'
  target_entity_ids: string[]
  source_refs: string[]
  rationale: string
  parameters: Record<string, unknown>
}

export interface AgentProposal {
  proposal_id: string
  run_id: string
  agent_role: AgentRole
  actions: ProposalAction[]
  snapshot_hash: string
  prompt_version: string
  model_version: string
}

export interface Conflict {
  conflict_id: string
  conflict_type: 'berth' | 'crane' | 'time_window' | 'preference'
  participant_roles: AgentRole[]
  action_ids: string[]
  resource_ids: string[]
  start_minute: number | null
  end_minute: number | null
  description: string
}

export interface RatioCount { numerator: number; denominator: number }

export interface CandidateMetrics {
  urgent_missed_teu: number
  total_vessel_delay_minutes: number
  max_vessel_delay_minutes: number
  recovery_minutes: number
  simulated_loss_cents: number
}

export interface ResolutionOption {
  option_id: string
  candidate_set_id: string
  policy: Record<string, unknown>
  plan: Record<string, unknown>
  result: { feasible: true; efficiency_metrics: CandidateMetrics }
  policy_hash: string
  plan_hash: string
  metrics_hash: string
}

export interface CandidateSet {
  candidate_set_id: string
  round_index: 1 | 2
  options: ResolutionOption[]
  supersedes_candidate_set_id: string | null
  created_from_action_ids: string[]
  created_from_concession_ids: string[]
}

export interface CandidateComparisonItem {
  option: ResolutionOption
  role_preference_counts: Record<AgentRole, RatioCount | null>
  retained_slot_codes: string[]
}

export interface ProposalCandidateWorkspace {
  run_id: string
  proposals: AgentProposal[]
  conflicts: Conflict[]
  candidate_set: CandidateSet
  comparison_items: CandidateComparisonItem[]
}

export type CandidateViewState =
  | { status: 'loading' }
  | { status: 'error'; error: { code: string; message: string } }
  | { status: 'ready'; workspace: ProposalCandidateWorkspace }
