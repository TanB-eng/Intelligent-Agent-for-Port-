import { act, cleanup, renderHook, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { RunApiClient } from './api'
import type { RunDetail, RunStatus } from './types'
import { useRunPolling } from './useRunPolling'


afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

function detail(status: RunStatus): RunDetail {
  return {
    run_id: 'run-1', scenario_id: 'competition-main', strategy: 'fcfs', status, stage: 'calculate_baseline', feasible: null,
    selection_mode: 'fcfs', degraded: false, created_at: '2026-07-19T00:00:00Z', updated_at: '2026-07-19T00:00:01Z',
    snapshot: { scenario_id: 'competition-main', scenario_version: '1.0.0', snapshot_schema_version: '1.2', scenario_start_at: '2026-07-14T00:00:00Z', planning_horizon_minutes: 4320, overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 }, berths: [], crane_capacity_calendar: [], vessels: [], cargo_batches: [], crane_rate_teu_per_hour: 20, cost_parameters: { delay_cost_cents_per_minute: 1, miss_penalty_cents_per_teu: 2, berth_change_cost_cents: 3 }, snapshot_hash: 'a'.repeat(64) },
    selected_option: null, result: null, last_event_seq: 1, pause_reason: null, failure: null, replay_mode: false,
  }
}

function client(getRun: RunApiClient['getRun']): RunApiClient {
  return { getRun, listScenarios: vi.fn(), getScenario: vi.fn(), createRun: vi.fn(), listRuns: vi.fn() }
}

describe('useRunPolling', () => {
  it('runs sequential non-overlapping polls until completion', async () => {
    vi.useFakeTimers()
    let resolveFirst!: (value: RunDetail) => void
    const getRun = vi.fn()
      .mockImplementationOnce(() => new Promise((resolve) => { resolveFirst = resolve }))
      .mockResolvedValueOnce(detail('completed'))
    const api = client(getRun)
    const { result } = renderHook(() => useRunPolling('run-1', api, 25))

    expect(getRun).toHaveBeenCalledTimes(1)
    await act(async () => { await vi.advanceTimersByTimeAsync(100) })
    expect(getRun).toHaveBeenCalledTimes(1)
    await act(async () => { resolveFirst(detail('running')); await Promise.resolve() })
    await act(async () => { await vi.advanceTimersByTimeAsync(25) })

    expect(getRun).toHaveBeenCalledTimes(2)
    expect(result.current.detail?.status).toBe('completed')
    await act(async () => { await vi.advanceTimersByTimeAsync(100) })
    expect(getRun).toHaveBeenCalledTimes(2)
  })

  it.each<RunStatus>(['completed', 'failed', 'paused'])('stops on terminal status %s', async (status) => {
    vi.useFakeTimers()
    const getRun = vi.fn().mockResolvedValue(detail(status))
    const api = client(getRun)
    renderHook(() => useRunPolling('run-1', api, 10))
    await act(async () => { await Promise.resolve(); await vi.advanceTimersByTimeAsync(50) })
    expect(getRun).toHaveBeenCalledTimes(1)
  })

  it('aborts an outstanding request on unmount and run-ID change', async () => {
    const signals: AbortSignal[] = []
    const getRun = vi.fn((_id, signal) => {
      signals.push(signal as AbortSignal)
      return new Promise<RunDetail>(() => undefined)
    })
    const api = client(getRun)
    const { rerender, unmount } = renderHook(({ runId }) => useRunPolling(runId, api), { initialProps: { runId: 'run-1' } })

    rerender({ runId: 'run-2' })
    expect(signals[0]?.aborted).toBe(true)
    expect(getRun).toHaveBeenLastCalledWith('run-2', expect.any(AbortSignal))
    unmount()
    expect(signals[1]?.aborted).toBe(true)
  })

  it('keeps the last server status and retries after a transient GET failure', async () => {
    vi.useFakeTimers()
    const getRun = vi.fn()
      .mockResolvedValueOnce(detail('running'))
      .mockRejectedValueOnce(new TypeError('network'))
      .mockResolvedValueOnce(detail('completed'))
    const api = client(getRun)
    const { result } = renderHook(() => useRunPolling('run-1', api, 20))

    await act(async () => { await Promise.resolve(); await vi.advanceTimersByTimeAsync(20) })
    expect(result.current.detail?.status).toBe('running')
    expect(result.current.error).toContain('暂时无法获取')
    await act(async () => { await vi.advanceTimersByTimeAsync(20) })

    expect(getRun).toHaveBeenCalledTimes(3)
    expect(result.current.detail?.status).toBe('completed')
    expect(result.current.error).toBe('')
  })
})
