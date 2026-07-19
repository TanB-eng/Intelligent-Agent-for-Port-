import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { RunApiClient } from './api'
import { PortOverview } from './PortOverview'
import { runDetail } from './testFixtures'


afterEach(cleanup)

function client(value: unknown, reject = false): RunApiClient {
  return {
    getRun: reject ? vi.fn().mockRejectedValue(value) : vi.fn().mockResolvedValue(value),
    listScenarios: vi.fn(), getScenario: vi.fn(), createRun: vi.fn(), listRuns: vi.fn(),
  }
}

describe('PortOverview', () => {
  it('restores a feasible run, resources, cargo, Gantt, and metrics from GET only', async () => {
    const api = client(runDetail())
    render(<PortOverview client={api} initialRunId="run-1" />)
    expect(await screen.findByText('约束校验通过')).toBeInTheDocument()
    expect(screen.getAllByText('海辰轮')).toHaveLength(2)
    expect(screen.getByText('cargo-1')).toBeInTheDocument()
    expect(screen.getByText('50%')).toBeInTheDocument()
    expect(screen.getByText('c'.repeat(64))).toBeInTheDocument()
    expect(screen.getByText('d'.repeat(64))).toBeInTheDocument()
    expect(screen.getByText('b'.repeat(64))).toBeInTheDocument()
    expect(api.getRun).toHaveBeenCalledWith('run-1', expect.any(AbortSignal))
    expect(api.createRun).not.toHaveBeenCalled()
  })

  it.each(['queued', 'running'] as const)('shows persisted %s state without fabricating results', async (status) => {
    render(<PortOverview client={client(runDetail({ status, feasible: null, result: null }))} initialRunId="run-1" />)
    expect(await screen.findByText(status)).toBeInTheDocument()
    expect(screen.queryByText('FCFS 恢复甘特图')).not.toBeInTheDocument()
  })

  it('shows infeasible reasons without Gantt or fake metrics', async () => {
    const base = runDetail()
    render(<PortOverview client={client(runDetail({ feasible: false, result: { feasible: false, plan: null, infeasible_reasons: [{ code: 'NO_BERTH_WINDOW', entity_type: 'vessel', entity_id: 'vessel-c1' }], efficiency_metrics: null, metrics_version: base.result!.metrics_version, metrics_hash: null } }))} initialRunId="run-1" />)
    expect(await screen.findByText(/NO_BERTH_WINDOW/)).toBeInTheDocument()
    expect(screen.queryByText('FCFS 恢复甘特图')).not.toBeInTheDocument()
    expect(screen.queryByText('模拟总损失')).not.toBeInTheDocument()
  })

  it('shows only safe failure fields and trace ID', async () => {
    const failure = { code: 'INTERNAL_ERROR', message: '运行失败，请联系管理员。', details: null, trace_id: 'trace-safe' }
    render(<PortOverview client={client(runDetail({ status: 'failed', feasible: null, result: null, failure }))} initialRunId="run-1" />)
    expect(await screen.findByText(failure.message)).toBeInTheDocument()
    expect(screen.getByText(/trace-safe/)).toBeInTheDocument()
    expect(screen.queryByText(/stack|exception/i)).not.toBeInTheDocument()
  })

  it('handles missing, unknown, and transient run reads distinctly', async () => {
    const { unmount } = render(<PortOverview client={client(runDetail())} initialRunId="" />)
    expect(screen.getByText('尚未选择运行')).toBeInTheDocument()
    unmount()

    const { unmount: unmountUnknown } = render(<PortOverview client={client({ code: 'NOT_FOUND' }, true)} initialRunId="missing" />)
    expect(await screen.findByRole('heading', { name: '运行记录不存在' })).toBeInTheDocument()
    unmountUnknown()

    render(<PortOverview client={client(new TypeError('network'), true)} initialRunId="run-1" />)
    expect(await screen.findByText('连接暂时中断')).toBeInTheDocument()
    expect(screen.queryByText('failed')).not.toBeInTheDocument()
  })
})
