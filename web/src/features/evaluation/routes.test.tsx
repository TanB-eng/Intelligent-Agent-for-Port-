import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

vi.mock('../reliability/ReliabilityPages', () => ({ ReliabilityReportPage: () => <div>existing reliability report</div> }))
vi.mock('./EvaluationOverview', () => ({ EvaluationOverview: () => <div>evaluation overview</div> }))

import { EvaluationReportsPage, routeDescriptors } from './routes'


describe('Module 09 reports composition', () => {
  it('directly composes the existing reliability report and evaluation overview', () => {
    render(<EvaluationReportsPage />)
    expect(screen.getByText('existing reliability report')).toBeInTheDocument()
    expect(screen.getByText('evaluation overview')).toBeInTheDocument()
    expect(routeDescriptors).toHaveLength(1)
    expect(routeDescriptors[0]).toMatchObject({ mountId: 'report', path: '/reports', moduleId: 'module-09-evaluation' })
  })
})
