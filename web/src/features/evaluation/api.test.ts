import { afterEach, describe, expect, it, vi } from 'vitest'

import { getLatestEvaluation } from './api'
import { reportFixture } from './types.test'


afterEach(() => vi.restoreAllMocks())

describe('evaluation API', () => {
  it('decodes the latest report', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => reportFixture }))
    await expect(getLatestEvaluation()).resolves.toEqual(reportFixture)
    expect(fetch).toHaveBeenCalledWith('/api/v1/evaluations/latest', { signal: undefined })
  })

  it('preserves ApiError code without parsing message text', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, json: async () => ({ error: { code: 'NOT_FOUND', message: 'none', details: null, trace_id: null } }) }))
    await expect(getLatestEvaluation()).rejects.toMatchObject({ error: { code: 'NOT_FOUND' } })
  })

  it('treats a legacy auxiliary-backend 404 as an empty report', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({ detail: 'Not Found' }) }))
    await expect(getLatestEvaluation()).rejects.toMatchObject({ error: { code: 'NOT_FOUND' } })
  })
})
