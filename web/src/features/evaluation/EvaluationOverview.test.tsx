import { render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { EvaluationOverview, EvaluationOverviewContent } from './EvaluationOverview'
import { reportFixture } from './types.test'


describe('EvaluationOverview', () => {
  it('renders server metrics, descriptive quartiles, paired delta and fake audit evidence', async () => {
    render(<EvaluationOverview load={vi.fn().mockResolvedValue(reportFixture)} />)
    await screen.findByText('三臂同源评测')
    expect(screen.getByText('FCFS')).toBeInTheDocument()
    expect(screen.getByText('单智能体')).toBeInTheDocument()
    expect(screen.getByText('多智能体')).toBeInTheDocument()
    expect(screen.getByText(/Q1 · 展示性/)).toBeInTheDocument()
    expect(screen.getByText(/配对差值/)).toBeInTheDocument()
    expect(screen.getAllByText(/可行率/)).toHaveLength(3)
    expect(screen.getByText(/固定假模型/)).toBeInTheDocument()
    expect(screen.getByText(/同源校验通过/)).toBeInTheDocument()
    expect(screen.getByText('Registered server claim.')).toBeInTheDocument()
    expect(document.body.textContent?.toLowerCase()).not.toMatch(/p[-_ ]?value|p 值/)
  })

  it('shows N/A and distinguishes confirmed real from not-run evidence', () => {
    const noDelta = structuredClone(reportFixture)
    noDelta.metrics[0].paired_delta_median_numerator = null
    noDelta.metrics[0].paired_delta_median_denominator = null
    noDelta.evaluation.real_model_confirmed = true
    noDelta.evaluation.estimated_cost_upper_bound_cents = 500
    noDelta.estimated_cost_cents = 320
    const { rerender } = render(<EvaluationOverviewContent report={noDelta} />)
    expect(screen.getByText(/N\/A/)).toBeInTheDocument()
    expect(screen.getByText(/已确认真实模型/)).toBeInTheDocument()
    expect(screen.getByText(/估算费用 320 分/)).toBeInTheDocument()

    const notRun = structuredClone(reportFixture)
    notRun.evaluation.actual_model_versions = []
    rerender(<EvaluationOverviewContent report={notRun} />)
    expect(screen.getByText(/真实评测未运行/)).toBeInTheDocument()
  })

  it('uses NOT_FOUND as an empty state and exposes other error codes', async () => {
    const missing = vi.fn().mockRejectedValue({ error: { code: 'NOT_FOUND', message: 'none', details: null, trace_id: null } })
    const { rerender } = render(<EvaluationOverview load={missing} />)
    await screen.findByText(/暂无完成的三臂评测/)
    rerender(<EvaluationOverview load={vi.fn().mockRejectedValue(new Error('boom'))} />)
    await waitFor(() => expect(screen.getByText(/INTERNAL_ERROR/)).toBeInTheDocument())
  })
})
