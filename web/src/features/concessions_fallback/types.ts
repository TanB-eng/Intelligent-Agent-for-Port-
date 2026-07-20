import type { ConsensusRunDetail, SelectedOption } from '../consensus_selection/types'
import type { SimulationResult } from '../run_api_frontend/types'


export type AgentRole = 'port' | 'carrier' | 'cargo_owner'
export type PatchType = 'reduce_crane_one' | 'extend_window_30' | 'remove_berth_preference' | 'lower_vessel_priority_one' | 'lower_non_emergency_cargo_one'

export interface Concession {
  concession_id: string
  candidate_set_id: string
  conflict_id: string
  owner_agent: AgentRole
  target_action_id: string
  patch_type: PatchType
  patch: Record<string, number | string | null>
  predicted_effect: Record<string, number>
}

export interface ConcessionBatchResult {
  applied: boolean
  concession_ids: string[]
  updated_action_ids: string[]
  source_candidate_set_id: string
  result_candidate_set_id: string | null
  realized_effect: Record<string, number> | null
  error_code: string | null
}

export interface TwoRoundCoordinationResult {
  run_id: string
  status: 'selected' | 'infeasible'
  round_count: 1 | 2
  candidate_set_id: string
  superseded_candidate_set_id: string | null
  selected_option: SelectedOption | null
  applied_concession_ids: string[]
  concession_batch_result: ConcessionBatchResult | null
  result: SimulationResult
}

export interface ConcessionRunDetail extends ConsensusRunDetail {
  concessions: Concession[]
  concession_batch_result: ConcessionBatchResult | null
  two_round_coordination_result: TwoRoundCoordinationResult | null
}
