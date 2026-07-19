import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { MetricCards } from './MetricCards'
import { runDetail } from './testFixtures'


afterEach(cleanup)

describe('MetricCards', () => {
  it('renders returned integer metrics and a positive-denominator percentage', () => {
    const metrics = runDetail().result?.efficiency_metrics
    if (!metrics) throw new Error('fixture metrics missing')
    render(<MetricCards metrics={metrics} />)
    expect(screen.getByText('50%')).toBeInTheDocument()
    expect(screen.getAllByText('330 min')).toHaveLength(2)
    expect(screen.queryByText(/协商|协调|让步/)).not.toBeInTheDocument()
  })

  it('uses N/A for zero denominator and attributes synthetic loss', () => {
    const metrics = runDetail().result?.efficiency_metrics
    if (!metrics) throw new Error('fixture metrics missing')
    render(<MetricCards metrics={{ ...metrics, urgent_ontime_teu: 0, urgent_total_teu: 0 }} />)
    expect(screen.getByText('N/A')).toBeInTheDocument()
    expect(screen.getByText('基于合成场景参数的估算')).toBeInTheDocument()
  })
})
