import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { DecisionReportView, NegotiationView } from './ConsensusViews'
import { consensusRunDetail } from './testFixtures'


afterEach(cleanup)

describe('Module 05 consensus views', () => {
  it('renders committed role responses with attribution and consensus', () => {
    render(<NegotiationView detail={consensusRunDetail()} />)
    expect(screen.getByRole('heading', { name: '单轮协商账本' })).toBeInTheDocument()
    expect(screen.getAllByText('模型输出')).toHaveLength(3)
    expect(screen.getByText('系统计算')).toBeInTheDocument()
    expect(screen.getAllByText('option-1').length).toBeGreaterThanOrEqual(4)
    expect(screen.getByText('三方共同接受该唯一选项')).toBeInTheDocument()
  })

  it('renders pending state without invented acceptance values', () => {
    render(<NegotiationView detail={consensusRunDetail({ negotiation_responses: [], selected_option: null, coordination_outcome: null, decision_trace: null })} />)
    expect(screen.getByText('等待三方评价')).toBeInTheDocument()
    expect(screen.queryByText('100%')).not.toBeInTheDocument()
  })

  it('discloses deterministic fallback, objections and N/A ratios', () => {
    render(<DecisionReportView detail={consensusRunDetail({
      selection_mode: 'deterministic_fallback',
      selected_option: {
        ...consensusRunDetail().selected_option!,
        selection_mode: 'deterministic_fallback',
        trigger_reason: 'no_consensus',
        objecting_agents: ['carrier', 'cargo_owner'],
        overridden_objections: [
          { agent_role: 'carrier', option_id: 'option-1', reason_code: 'delay_exceeded' },
          { agent_role: 'cargo_owner', option_id: 'option-1', reason_code: 'cargo_deadline_risk' },
        ],
      },
      coordination_outcome: {
        ...consensusRunDetail().coordination_outcome!,
        stakeholder_acceptance_count: 1,
        unanimous_consensus: false,
        objecting_agent_count: 2,
        overridden_objection_count: 2,
        forced_selection: true,
        role_preference_satisfaction: { port: { numerator: 1, denominator: 2 }, carrier: null, cargo_owner: { numerator: 1, denominator: 1 } },
      },
    })} />)
    expect(screen.getAllByText('确定性兜底 · 非共识')).toHaveLength(2)
    expect(screen.getAllByText(/carrier/).length).toBeGreaterThanOrEqual(2)
    expect(screen.getByText('N/A')).toBeInTheDocument()
    expect(screen.getByLabelText('最终恢复调度')).toBeInTheDocument()
  })

  it('suppresses final report and gantt on integrity failure', () => {
    render(<DecisionReportView detail={consensusRunDetail({
      status: 'failed',
      selected_option: null,
      coordination_outcome: null,
      decision_trace: null,
      result: null,
      failure: { code: 'INTEGRITY_CHECK_FAILED', message: '完整性检查失败', details: null, trace_id: 'trace-1' },
    })} />)
    expect(screen.getByText('最终候选未通过完整性检查')).toBeInTheDocument()
    expect(screen.queryByLabelText('最终恢复调度')).not.toBeInTheDocument()
  })

  it('keeps long bounded reasons inside the responsive timeline ledger', () => {
    const detail = consensusRunDetail()
    detail.negotiation_responses[0] = {
      ...detail.negotiation_responses[0],
      acceptable_option_ids: [],
      rejections: [{ option_id: 'option-1', reason_code: 'other_bounded', blocking_action_ids: ['action-with-a-long-stable-reference-that-must-wrap'] }],
    }
    const { container } = render(<NegotiationView detail={detail} />)
    expect(container.querySelector('.response-rail')).toBeInTheDocument()
    expect(screen.getByText('action-with-a-long-stable-reference-that-must-wrap')).toBeInTheDocument()
  })
})
