import { afterEach, describe, expect, it, vi } from 'vitest'

import { getLatestConsensusRun } from './api'
import { consensusRunDetail } from './testFixtures'


afterEach(() => vi.unstubAllGlobals())

describe('consensus API adapter', () => {
  it('loads the latest multi-agent run and its typed detail', async () => {
    const detail = consensusRunDetail()
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ items: [{ run_id: 'fcfs-1', strategy: 'fcfs' }, { run_id: 'run-1', strategy: 'multi_agent' }], total: 2, limit: 20, offset: 0 }) })
      .mockResolvedValueOnce({ ok: true, json: async () => detail })
    vi.stubGlobal('fetch', fetchMock)
    expect(await getLatestConsensusRun()).toEqual(detail)
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/v1/runs/run-1', expect.anything())
  })

  it('returns null when there is no multi-agent run', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ items: [], total: 0, limit: 20, offset: 0 }) }))
    expect(await getLatestConsensusRun()).toBeNull()
  })
})
