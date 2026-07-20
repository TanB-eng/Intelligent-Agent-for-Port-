import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ScenarioConsole } from './ScenarioConsole'
import type { RunApiClient } from './api'
import type { ScenarioConsoleEventExtension } from './ScenarioConsole'

afterEach(cleanup)


const summary = {
  scenario_id: 'competition-main',
  scenario_version: '1.0.0',
  name: '比赛主场景',
  description: '台风后恢复调度',
  preset_kind: 'competition',
  synthetic_data: true,
  default_closure_minutes: 480,
  berth_count: 2,
  crane_capacity: 4,
} as const

const template = {
  scenario_id: 'competition-main',
  scenario_version: '1.0.0',
  snapshot_schema_version: '1.2',
  scenario_start_at: '2026-07-14T00:00:00Z',
  planning_horizon_minutes: 4320,
  overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
  berths: [{ berth_id: 'berth-c1', name: '一号泊位', compatible_vessel_ids: [], availability: [] }],
  crane_capacity_calendar: [],
  vessels: [],
  cargo_batches: [],
  crane_rate_teu_per_hour: 20,
  cost_parameters: { delay_cost_cents_per_minute: 1, miss_penalty_cents_per_teu: 2, berth_change_cost_cents: 3 },
  allowed_override_ranges: {
    closure_minutes: { minimum: 0, maximum: 1440, default: 480 },
    closed_berth_ids: { allowed_values: ['berth-c1'], default: [] },
    available_crane_count: { minimum: 1, maximum: 4, default: 4 },
  },
}

function fakeClient(): RunApiClient {
  return {
    listScenarios: vi.fn().mockResolvedValue({ items: [summary], total: 1 }),
    getScenario: vi.fn().mockResolvedValue(template),
    createRun: vi.fn().mockResolvedValue({
      run_id: 'run-1', status: 'queued', stage: 'freeze_snapshot', snapshot_hash: 'a'.repeat(64), created_at: '2026-07-19T00:00:00Z',
    }),
    listRuns: vi.fn(),
    getRun: vi.fn(),
  }
}

describe('ScenarioConsole', () => {
  it('applies extension overrides without posting until explicit confirmation', async () => {
    const client = fakeClient()
    const EventExtension: ScenarioConsoleEventExtension = ({ scenarioId, scenarioTemplate, draftOverrides, applyDraftOverrides }) => (
      <div>
        <span>{scenarioId}:{scenarioTemplate?.scenario_version}:{draftOverrides.closure_minutes}</span>
        <button onClick={() => applyDraftOverrides({ closure_minutes: 600, closed_berth_ids: ['berth-c1'], available_crane_count: 2 })}>应用测试建议</button>
      </div>
    )
    render(<ScenarioConsole client={client} eventExtension={EventExtension} />)

    expect(await screen.findByText('competition-main:1.0.0:480')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: '应用测试建议' }))

    expect(screen.getByRole('spinbutton', { name: '封港时长' })).toHaveValue(600)
    expect(screen.getByRole('spinbutton', { name: '可用岸桥' })).toHaveValue(2)
    expect(client.createRun).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: '确认并启动 FCFS' }))
    await waitFor(() => expect(client.createRun).toHaveBeenCalledWith(expect.objectContaining({
      overrides: { closure_minutes: 600, closed_berth_ids: ['berth-c1'], available_crane_count: 2 },
    })))
  })

  it('loads API ranges and starts exactly one confirmed FCFS run', async () => {
    const client = fakeClient()
    render(<ScenarioConsole client={client} />)

    expect(await screen.findByRole('heading', { level: 2, name: '比赛主场景' })).toBeInTheDocument()
    expect(await screen.findByText('FCFS · 先到先服务')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: '确认并启动 FCFS' }))

    await waitFor(() => expect(client.createRun).toHaveBeenCalledTimes(1))
    expect(await screen.findByText(/run-1/)).toBeInTheDocument()
  })

  it('shows stable empty and error-code states', async () => {
    const empty = fakeClient()
    empty.listScenarios = vi.fn().mockResolvedValue({ items: [], total: 0 })
    const { unmount } = render(<ScenarioConsole client={empty} />)
    expect(await screen.findByText('暂无可用场景')).toBeInTheDocument()
    unmount()

    const busy = fakeClient()
    busy.createRun = vi.fn().mockRejectedValue({ code: 'RUN_ALREADY_ACTIVE', message: 'busy' })
    render(<ScenarioConsole client={busy} />)
    expect(await screen.findByRole('heading', { level: 2, name: '比赛主场景' })).toBeInTheDocument()
    const start = screen.getByRole('button', { name: '确认并启动 FCFS' })
    await waitFor(() => expect(start).toBeEnabled())
    fireEvent.click(start)
    expect(await screen.findByText('已有运行正在执行，请稍后再试。')).toBeInTheDocument()
  })

  it('blocks values outside API-provided ranges without posting', async () => {
    const client = fakeClient()
    render(<ScenarioConsole client={client} />)
    const closure = await screen.findByRole('spinbutton', { name: '封港时长' })

    fireEvent.change(closure, { target: { value: '1441' } })

    expect(screen.getByRole('button', { name: '确认并启动 FCFS' })).toBeDisabled()
    expect(screen.getByRole('alert')).toHaveTextContent('封港时长须在 0–1440 分钟之间。')
    expect(client.createRun).not.toHaveBeenCalled()
  })

  it.each([
    ['NOT_FOUND', '场景已不存在，请刷新目录。'],
    ['VALIDATION_ERROR', '覆盖参数不符合场景约束，请检查后重试。'],
  ])('branches on %s without parsing message text', async (code, expected) => {
    const client = fakeClient()
    client.createRun = vi.fn().mockRejectedValue({ code, message: 'untrusted prose' })
    render(<ScenarioConsole client={client} />)
    await screen.findByRole('heading', { level: 2, name: '比赛主场景' })
    const start = screen.getByRole('button', { name: '确认并启动 FCFS' })
    await waitFor(() => expect(start).toBeEnabled())
    fireEvent.click(start)

    expect(await screen.findByRole('alert')).toHaveTextContent(expected)
  })

  it('prevents a second POST while creation is pending', async () => {
    let resolveRun!: (value: Awaited<ReturnType<RunApiClient['createRun']>>) => void
    const client = fakeClient()
    client.createRun = vi.fn().mockImplementation(() => new Promise((resolve) => { resolveRun = resolve }))
    render(<ScenarioConsole client={client} />)
    await screen.findByRole('heading', { level: 2, name: '比赛主场景' })
    const start = screen.getByRole('button', { name: '确认并启动 FCFS' })
    await waitFor(() => expect(start).toBeEnabled())

    fireEvent.click(start)
    fireEvent.click(start)

    expect(client.createRun).toHaveBeenCalledTimes(1)
    expect(start).toBeDisabled()
    resolveRun({ run_id: 'run-1', status: 'queued', stage: 'freeze_snapshot', snapshot_hash: 'a'.repeat(64), created_at: '2026-07-19T00:00:00Z' })
    expect(await screen.findByText(/run-1/)).toBeInTheDocument()
  })
})
