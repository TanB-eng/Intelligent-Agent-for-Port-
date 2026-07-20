import { runDetail } from '../run_api_frontend/testFixtures'
import type { ConsensusRunDetail } from './types'


export function consensusRunDetail(overrides: Partial<ConsensusRunDetail> = {}): ConsensusRunDetail {
  return {
    ...runDetail({ strategy: 'multi_agent', selection_mode: 'consensus' }),
    negotiation_responses: ['port', 'carrier', 'cargo_owner'].map((agent_role) => ({
      response_id: `response-${agent_role}`,
      agent_role: agent_role as 'port' | 'carrier' | 'cargo_owner',
      round_index: 1,
      candidate_set_id: 'set-1',
      acceptable_option_ids: ['option-1'],
      rejections: [],
      selected_concession_id: null,
    })),
    selected_option: {
      option_id: 'option-1', candidate_set_id: 'set-1', selection_mode: 'consensus', trigger_reason: 'single_consensus',
      rationale: '三方共同接受该唯一选项', objecting_agents: [], overridden_objections: [], consensus_set_option_ids: ['option-1'],
    },
    coordination_outcome: {
      stakeholder_acceptance_count: 3, unanimous_consensus: true, objecting_agent_count: 0, overridden_objection_count: 0,
      forced_selection: false, applied_concession_count: 0,
      role_preference_satisfaction: { port: { numerator: 1, denominator: 2 }, carrier: null, cargo_owner: { numerator: 1, denominator: 1 } },
      min_role_preference_satisfaction: { numerator: 1, denominator: 2 },
    },
    decision_trace: {
      run_id: 'run-1', proposal_ids: [], conflict_ids: [], candidate_set_ids: ['set-1'], response_ids: ['response-port', 'response-carrier', 'response-cargo_owner'],
      concession_ids: [], selected_option_id: 'option-1', policy_hash: 'c'.repeat(64), plan_hash: 'd'.repeat(64), metrics_hash: 'b'.repeat(64), event_seq_start: 4, event_seq_end: 6,
    },
    ...overrides,
  }
}
