import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { ConcessionNegotiationView, ConcessionReportView, normalizeConcessionDetail } from './ConcessionViews'
import { concessionRunDetail } from './testFixtures'


afterEach(cleanup)

describe('Module 06 composed views', () => {
  it('normalizes absent Module 06 fields without inventing concessions', () => {
    const detail = normalizeConcessionDetail(concessionRunDetail({
      concessions: undefined as never,
      concession_batch_result: undefined as never,
      two_round_coordination_result: undefined as never,
    }))
    expect(detail.concessions).toEqual([])
    expect(detail.concession_batch_result).toBeNull()
    expect(detail.two_round_coordination_result).toBeNull()
  })

  it('keeps first-round-only negotiation content and a not-applicable concession state', () => {
    render(<ConcessionNegotiationView detail={concessionRunDetail({ concessions: [], concession_batch_result: null, two_round_coordination_result: null })} />)
    expect(screen.getByRole('heading', { name: '单轮协商账本' })).toBeInTheDocument()
    expect(screen.getByText('本次未进入让步')).toBeInTheDocument()
  })

  it('renders owner, target, patch, conflict, applied state, supersession and distinct effects', () => {
    render(<ConcessionNegotiationView detail={concessionRunDetail()} />)
    expect(screen.getAllByText('港口运营').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('action-port-crane')).toBeInTheDocument()
    expect(screen.getByText('reduce_crane_one')).toBeInTheDocument()
    expect(screen.getByText('conflict-1')).toBeInTheDocument()
    expect(screen.getByText('已应用')).toBeInTheDocument()
    expect(screen.getByText('set-1 · 已失效')).toBeInTheDocument()
    expect(screen.getByText('引擎预估')).toBeInTheDocument()
    expect(screen.getByText('重算结果')).toBeInTheDocument()
  })

  it('labels second-round fallback with objections and concessions', () => {
    const detail = concessionRunDetail()
    detail.selected_option = {
      ...detail.selected_option!, selection_mode: 'deterministic_fallback', trigger_reason: 'no_consensus',
      objecting_agents: ['carrier'], overridden_objections: [{ agent_role: 'carrier', option_id: 'option-1', reason_code: 'delay_exceeded' }],
    }
    detail.coordination_outcome = { ...detail.coordination_outcome!, forced_selection: true, stakeholder_acceptance_count: 2, objecting_agent_count: 1, overridden_objection_count: 1, applied_concession_count: 1 }
    render(<ConcessionReportView detail={detail} />)
    expect(screen.getAllByText('确定性兜底 · 非共识').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText(/已应用让步 1/)).toBeInTheDocument()
    expect(screen.getAllByText(/carrier/).length).toBeGreaterThanOrEqual(1)
  })

  it('renders planless business infeasibility without consensus or gantt claims', () => {
    const detail = concessionRunDetail({
      feasible: false,
      selection_mode: null,
      selected_option: null,
      coordination_outcome: null,
      decision_trace: null,
      result: { ...concessionRunDetail().result!, feasible: false, plan: null, efficiency_metrics: null, metrics_hash: null, infeasible_reasons: [{ code: 'NO_FEASIBLE_SLOT', entity_type: 'vessel', entity_id: 'vessel-c1' }] },
      two_round_coordination_result: {
        ...concessionRunDetail().two_round_coordination_result!, status: 'infeasible', selected_option: null,
        result: { ...concessionRunDetail().result!, feasible: false, plan: null, efficiency_metrics: null, metrics_hash: null, infeasible_reasons: [{ code: 'NO_FEASIBLE_SLOT', entity_type: 'vessel', entity_id: 'vessel-c1' }] },
      },
    })
    render(<ConcessionReportView detail={detail} />)
    expect(screen.getByText('业务不可行')).toBeInTheDocument()
    expect(screen.getByText(/NO_FEASIBLE_SLOT/)).toBeInTheDocument()
    expect(screen.queryByLabelText('最终恢复调度')).not.toBeInTheDocument()
    expect(screen.queryByText('唯一共识')).not.toBeInTheDocument()
  })
})
