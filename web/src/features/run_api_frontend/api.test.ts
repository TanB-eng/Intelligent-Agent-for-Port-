import { afterEach, describe, expect, it, vi } from 'vitest'

import { createRun, getRun, getScenario, listRuns, listScenarios } from './api'


afterEach(() => vi.unstubAllGlobals())

describe('run api client', () => {
  it('uses declared endpoints and does not retry POST', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ items: [], total: 0 })))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ error: { code: 'RUN_ALREADY_ACTIVE', message: 'busy', details: null, trace_id: null } }), { status: 409 }),
      )
    vi.stubGlobal('fetch', fetchMock)

    await expect(listScenarios()).resolves.toEqual({ items: [], total: 0 })
    await expect(
      createRun({
        scenario_id: 'competition-main',
        overrides: { closure_minutes: 480, closed_berth_ids: [], available_crane_count: 4 },
        strategy: 'fcfs',
        reference_preference_set_id: null,
      }),
    ).rejects.toMatchObject({ code: 'RUN_ALREADY_ACTIVE' })
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(fetchMock.mock.calls[1]?.[1]).toMatchObject({ method: 'POST' })
  })

  it('forwards abort signals to detail reads', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ run_id: 'run-1' })))
    vi.stubGlobal('fetch', fetchMock)
    const controller = new AbortController()

    await getRun('run-1', controller.signal)

    expect(fetchMock).toHaveBeenCalledWith('/api/v1/runs/run-1', expect.objectContaining({ signal: controller.signal }))
  })

  it('uses the declared template, list, and encoded detail endpoints', async () => {
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(new Response('{}')))
    vi.stubGlobal('fetch', fetchMock)
    const controller = new AbortController()

    await getScenario('competition main', controller.signal)
    await listRuns('completed', controller.signal)
    await getRun('run/1', controller.signal)

    expect(fetchMock.mock.calls.map(([path]) => path)).toEqual([
      '/api/v1/scenarios/competition%20main',
      '/api/v1/runs?status=completed',
      '/api/v1/runs/run%2F1',
    ])
    expect(fetchMock.mock.calls.every(([, init]) => init.signal === controller.signal)).toBe(true)
  })
})
