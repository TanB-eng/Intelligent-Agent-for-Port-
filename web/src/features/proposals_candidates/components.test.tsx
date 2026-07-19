import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { CandidateComparison } from './CandidateComparison'
import { ConflictMatrix } from './ConflictMatrix'
import { ProposalCards } from './ProposalCards'
import type { ProposalCandidateWorkspace } from './types'


const hash = (value: string) => value.repeat(64)

const workspace: ProposalCandidateWorkspace = {
  run_id: 'run-1',
  proposals: [
    {
      proposal_id: 'proposal-port', run_id: 'run-1', agent_role: 'port', snapshot_hash: hash('a'), prompt_version: 'proposal-v1', model_version: 'fake-v1',
      actions: [{ action_id: 'action-port', action_type: 'request_crane_count', target_entity_ids: ['vessel-c1'], source_refs: ['snapshot.crane_capacity_calendar'], rationale: '请求三台岸桥', parameters: { vessel_id: 'vessel-c1', crane_count: 3 } }],
    },
    { proposal_id: 'proposal-carrier', run_id: 'run-1', agent_role: 'carrier', snapshot_hash: hash('a'), prompt_version: 'proposal-v1', model_version: 'fake-v1', actions: [] },
    { proposal_id: 'proposal-cargo', run_id: 'run-1', agent_role: 'cargo_owner', snapshot_hash: hash('a'), prompt_version: 'proposal-v1', model_version: 'fake-v1', actions: [] },
  ],
  conflicts: [{ conflict_id: 'conflict-1', conflict_type: 'crane', participant_roles: ['port', 'carrier'], action_ids: ['action-port'], resource_ids: ['cranes'], start_minute: 480, end_minute: 600, description: '岸桥软需求超过容量' }],
  candidate_set: {
    candidate_set_id: 'set-1', round_index: 1, supersedes_candidate_set_id: null, created_from_action_ids: ['action-port'], created_from_concession_ids: [],
    options: [{
      option_id: 'option-1', candidate_set_id: 'set-1', policy_hash: hash('b'), plan_hash: hash('c'), metrics_hash: hash('d'), policy: {}, plan: {},
      result: { feasible: true, efficiency_metrics: { urgent_missed_teu: 1, total_vessel_delay_minutes: 120, max_vessel_delay_minutes: 60, recovery_minutes: 180, simulated_loss_cents: 9000 } },
    }],
  },
  comparison_items: [{
    option: undefined as never,
    role_preference_counts: { port: { numerator: 2, denominator: 3 }, carrier: null, cargo_owner: { numerator: 1, denominator: 1 } },
    retained_slot_codes: ['balance_best'],
  }],
}
workspace.comparison_items[0].option = workspace.candidate_set.options[0]


describe('Module 04 presentational components', () => {
  it('renders proposal cards with model attribution and sources', () => {
    render(<ProposalCards proposals={workspace.proposals} />)
    expect(screen.getAllByText('模型输出')).toHaveLength(3)
    expect(screen.getByText('请求三台岸桥')).toBeInTheDocument()
    expect(screen.getByText('snapshot.crane_capacity_calendar')).toBeInTheDocument()
  })

  it('renders conflicts with deterministic engine attribution', () => {
    render(<ConflictMatrix conflicts={workspace.conflicts} />)
    expect(screen.getByText('引擎计算')).toBeInTheDocument()
    expect(screen.getByText('cranes')).toBeInTheDocument()
    expect(screen.getByText('480–600 分钟')).toBeInTheDocument()
  })

  it('renders returned candidate metrics, N/A, slots, and verification', () => {
    render(<CandidateComparison state={{ status: 'ready', workspace }} />)
    expect(screen.getByText('120')).toBeInTheDocument()
    expect(screen.getByText(/carrier: N\/A/)).toBeInTheDocument()
    expect(screen.getByText('balance_best')).toBeInTheDocument()
    expect(screen.getByText('约束校验通过')).toBeInTheDocument()
  })

  it('renders loading, empty, and typed error states without message parsing', () => {
    const { rerender } = render(<CandidateComparison state={{ status: 'loading' }} />)
    expect(screen.getByText('候选生成中')).toBeInTheDocument()
    rerender(<CandidateComparison state={{ status: 'error', error: { code: 'VALIDATION_ERROR', message: 'arbitrary text' } }} />)
    expect(screen.getByText('提案校验失败')).toBeInTheDocument()
    rerender(<CandidateComparison state={{ status: 'ready', workspace: { ...workspace, candidate_set: { ...workspace.candidate_set, options: [] }, comparison_items: [] } }} />)
    expect(screen.getByText('没有可行候选')).toBeInTheDocument()
  })
})
