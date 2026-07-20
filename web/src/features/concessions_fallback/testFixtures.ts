import { consensusRunDetail } from '../consensus_selection/testFixtures'
import type { ConcessionRunDetail } from './types'


export function concessionRunDetail(overrides: Partial<ConcessionRunDetail> = {}): ConcessionRunDetail {
  const base = consensusRunDetail()
  return {
    ...base,
    concessions: [{
      concession_id: 'concession-port', candidate_set_id: 'set-1', conflict_id: 'conflict-1', owner_agent: 'port',
      target_action_id: 'action-port-crane', patch_type: 'reduce_crane_one', patch: { crane_count: 2 },
      predicted_effect: { crane_count_delta: -1 },
    }],
    concession_batch_result: {
      applied: true, concession_ids: ['concession-port'], updated_action_ids: ['action-port-crane'],
      source_candidate_set_id: 'set-1', result_candidate_set_id: 'set-2',
      realized_effect: { formal_option_count: 2 }, error_code: null,
    },
    two_round_coordination_result: {
      run_id: 'run-1', status: 'selected', round_count: 2, candidate_set_id: 'set-2',
      superseded_candidate_set_id: 'set-1', selected_option: base.selected_option,
      applied_concession_ids: ['concession-port'], concession_batch_result: null, result: base.result!,
    },
    ...overrides,
  }
}
