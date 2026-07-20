import type { RunDetail } from '../run_api_frontend/types'

export type AgentRole = 'port' | 'carrier' | 'cargo_owner'
export interface RatioCount { numerator: number; denominator: number }
export interface Rejection { option_id: string; reason_code: string; blocking_action_ids: string[] }
export interface NegotiationResponse {
  response_id: string; agent_role: AgentRole; round_index: 1 | 2; candidate_set_id: string
  acceptable_option_ids: string[]; rejections: Rejection[]; selected_concession_id: string | null
}
export interface SelectedOption {
  option_id: string; candidate_set_id: string
  selection_mode: 'consensus' | 'coordinator' | 'deterministic_fallback'
  trigger_reason: string; rationale: string; objecting_agents: AgentRole[]
  overridden_objections: Array<{ agent_role: AgentRole; option_id: string; reason_code: string }>
  consensus_set_option_ids: string[]
}
export interface CoordinationOutcome {
  stakeholder_acceptance_count: number; unanimous_consensus: boolean; objecting_agent_count: number
  overridden_objection_count: number; forced_selection: boolean; applied_concession_count: number
  role_preference_satisfaction: Record<AgentRole, RatioCount | null>
  min_role_preference_satisfaction: RatioCount | null
}
export interface DecisionTrace {
  run_id: string; proposal_ids: string[]; conflict_ids: string[]; candidate_set_ids: string[]
  response_ids: string[]; concession_ids: string[]; selected_option_id: string
  policy_hash: string; plan_hash: string; metrics_hash: string; event_seq_start: number; event_seq_end: number
}
export interface ConsensusRunDetail extends Omit<RunDetail, 'selected_option'> {
  negotiation_responses: NegotiationResponse[]
  selected_option: SelectedOption | null
  coordination_outcome: CoordinationOutcome | null
  decision_trace: DecisionTrace | null
}
