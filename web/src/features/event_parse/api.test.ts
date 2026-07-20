import { afterEach, describe, expect, it, vi } from 'vitest'

import { parseEvent } from './api'


afterEach(() => vi.unstubAllGlobals())

const parsedEvent = {
  scenario_id: 'competition-main',
  event_type: 'TYPHOON_CLOSURE',
  suggested_overrides: {
    closure_minutes: 480,
    closed_berth_ids: [],
    available_crane_count: 4,
  },
  warnings: ['请确认关闭泊位'],
  source: 'model_suggestion',
  model_version: 'deepseek-chat-test',
  prompt_version: 'event-parse-v1',
} as const

describe('event parse api client', () => {
  it('posts the exact request once and forwards abort signal', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(parsedEvent)))
    vi.stubGlobal('fetch', fetchMock)
    const controller = new AbortController()

    await expect(parseEvent({ scenario_id: 'competition-main', event_text: '台风封港' }, controller.signal)).resolves.toEqual(parsedEvent)

    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/events/parse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario_id: 'competition-main', event_text: '台风封港' }),
      signal: controller.signal,
    })
  })

  it.each([404, 422, 503])('maps ApiError code for HTTP %s without retry', async (status) => {
    const code = status === 404 ? 'NOT_FOUND' : status === 422 ? 'VALIDATION_ERROR' : 'MODEL_UNAVAILABLE'
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: { code, message: 'untrusted prose', details: null, trace_id: null } }), { status }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(parseEvent({ scenario_id: 'competition-main', event_text: '台风' })).rejects.toMatchObject({ code })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('rejects malformed success data instead of accepting unknown fields', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ ...parsedEvent, confirmed: true })))
    vi.stubGlobal('fetch', fetchMock)

    await expect(parseEvent({ scenario_id: 'competition-main', event_text: '台风' })).rejects.toThrow(/响应契约/)
  })
})
